import os
import requests
from dotenv import load_dotenv
from google.transit import gtfs_realtime_pb2
from concurrent.futures import ThreadPoolExecutor
from requests.adapters import HTTPAdapter
from urllib3.util import Retry

# Configuration loading
load_dotenv()
BKK_API_KEY = os.getenv("BKK_API_KEY")
RT_BASE_URL = "https://go.bkk.hu/api/query/v1/ws/gtfs-rt/full"
FUTAR_BASE_URL = "https://go.bkk.hu/api/query/v1/ws/otp/api/where"

# Session configuration
bkk_session = requests.Session()
retries = Retry(total=3, backoff_factor=0.3, status_forcelist=[500, 502, 503, 504])
bkk_session.mount('https://', HTTPAdapter(max_retries=retries))

# Detect nearby public transportation stops
def find_nearby_stations(lat, lon):
    # Use the FUTÁR interface to find all BKK stations (within a 500-meter radius.
    if not lat or not lon or not BKK_API_KEY:
        return "Budapest City Center"

    url = f"{FUTAR_BASE_URL}/stops-for-location.json"
    params = {"lat": lat, "lon": lon, "radius": 500, "key": BKK_API_KEY}

    try:
        response = bkk_session.get(url, params=params, timeout=5)
        data = response.json()
        stops = data.get("data", {}).get("list", [])
        if not stops:
            return "a nearby transit hub"
        
        return " or ".join([s.get("name") for s in stops[:2]])
    except Exception as e:
        print(f"FUTÁR API Error: {e}")
        return "your current neighborhood"

# Scraping Protobuf data
def fetch_feed(endpoint, timeout):
    url = f"{RT_BASE_URL}/{endpoint}.pb?key={BKK_API_KEY}"
    response = bkk_session.get(url, timeout=timeout)
    response.raise_for_status()
    feed = gtfs_realtime_pb2.FeedMessage()
    feed.ParseFromString(response.content)
    return feed

def process_alerts():
    try:
        feed = fetch_feed("Alerts", timeout=5)
        count = sum(1 for e in feed.entity if e.HasField("alert"))
        return {"alert_count": count, "active_alerts": count > 0, "alerts_ok": True}
    except: return {"active_alerts": False, "alerts_ok": False}

def process_delays():
    try:
        feed = fetch_feed("TripUpdates", timeout=12)
        stats = {"total": 0, "delayed": 0, "impact_score": 0}
        for entity in feed.entity:
            if not entity.HasField("trip_update"): continue
            update = entity.trip_update
            stats["total"] += 1
            route_id = update.trip.route_id
            weight = 10 if route_id.startswith('M') else 5 if route_id.startswith('H') else 1
            
            delays = [stu.arrival.delay for stu in update.stop_time_update if stu.HasField("arrival")]
            max_d = max(delays) if delays else 0
            
            if max_d > 180:
                stats["delayed"] += 1
                stats["impact_score"] += weight
                
        ratio = stats["delayed"] / stats["total"] if stats["total"] > 0 else 0
        level = "high" if ratio > 0.3 or stats["impact_score"] > 150 else "medium" if ratio > 0.1 else "low"
        return {"delay_level": level, "delay_ratio": round(ratio, 2), "delays_ok": True}
    except: return {"delay_level": "unknown", "delays_ok": False}

# Provided for Controller to call
def get_transit_data(lat=None, lon=None):
    if not BKK_API_KEY:
        return {"transit_status": "no_api_key", "source_ok": False}

    # Finding stations and checking road conditions
    with ThreadPoolExecutor(max_workers=3) as executor:
        f_nearby = executor.submit(find_nearby_stations, lat, lon)
        f_alerts = executor.submit(process_alerts)
        f_delays = executor.submit(process_delays)
        
        res = {**f_alerts.result(), **f_delays.result()}
        res["nearest_station"] = f_nearby.result()

    if res.get("delay_level") == "high":
        status = "disrupted"
    elif res.get("active_alerts") or res.get("delay_level") == "medium":
        status = "normal_with_issues"
    else:
        status = "normal"

    res["transit_status"] = status
    res["source_ok"] = res.get("delays_ok", False) or res.get("alerts_ok", False)
    return res