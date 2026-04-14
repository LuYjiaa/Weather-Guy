import geocoder
from flask import jsonify, request
from Services.transit_service import get_transit_data
from Services.ai_service import generate_persona_message
from Services.decision_service import decide_mode
from Services.weather_service import get_weather_data 

def handle_ai_request():
    data = request.get_json() or {}
    
    lat = data.get("lat")
    lon = data.get("lon")
    
    if lat is None or lon is None:
        g = geocoder.ip('me')
        if g.latlng:
            lat, lon = g.latlng[0], g.latlng[1]
        else:
            lat, lon = 47.5052, 19.0619

    try:
        transit_info = get_transit_data(lat, lon) 
        weather = get_weather_data(lat, lon)
        decision = decide_mode(weather, transit_info)
        persona = data.get("persona", "The Dry Wit")
        
        message = generate_persona_message(weather, transit_info, decision, persona)
        
        return jsonify({
            "message": message
        })
    except Exception as e:
        return jsonify({"error": f"{str(e)}"}), 500