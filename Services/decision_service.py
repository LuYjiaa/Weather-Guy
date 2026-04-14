def decide_mode(weather, transit):

    # Extracting core metrics
    uvi = weather.get("uvi", 0)
    wind = weather.get("wind_speed", 0)
    pop = weather.get("pop", 0)
    temp = weather.get("temp", 22)
    condition = (weather.get("condition") or "").lower()
    
    impact_score = transit.get("impact_score", 0)
    transit_status = transit.get("transit_status", "unknown")
    nearest_st = transit.get("nearest_station", "").lower()
    
    # Define extreme state
    is_rainy = "rain" in condition or pop >= 0.5
    is_extreme_wind = wind >= 15 
    is_extreme_temp = temp >= 35 or temp <= -5
    
    # Calculate the push factor for abandoning public transportation.
    push_to_walk = 0
    if transit_status == "disrupted": push_to_walk += 60
    if impact_score > 150: push_to_walk += 40
    
    # If you're near a subway station or bus routes 4/6, reduce your motivation to give up.
    if any(m in nearest_st for m in ["m1", "m2", "m3", "m4"]):
        push_to_walk -= 20 
    elif "4" in nearest_st or "6" in nearest_st:
        push_to_walk -= 10 

    if transit.get("delay_level") == "high": push_to_walk += 20
    
    # Calculate Environment Resistance
    resistance = 0
    if is_rainy: resistance += 50
    if is_extreme_temp: resistance += 40
    if uvi >= 7: resistance += 20
    if is_extreme_wind: resistance += 30

    # decision making
    reason_tags = []
    
    # Choose walking or cycling
    if push_to_walk > resistance:
        recommended_mode = "walking" if is_extreme_wind else "walking_or_bike"
        reason_tags.append("avoiding_transit_chaos")
    # public transportation
    elif resistance > 50:
        recommended_mode = "public_transport"
        reason_tags.append("shelter_from_weather")
    else:
        recommended_mode = "walking_or_public_transport"
        reason_tags.append("balanced_conditions")

    weather_map = {
        is_rainy: "rain_risk",
        uvi >= 7: "high_uv",
        wind >= 10: "strong_wind",
        temp >= 32: "heat_risk",
        temp <= 5: "cold_risk"
    }
    reason_tags.extend([tag for cond, tag in weather_map.items() if cond])
    # targeted tags for nearby transit options
    if "4" in nearest_st or "6" in nearest_st:
        reason_tags.append("near_tram_4_6")
    if any(m in nearest_st for m in ["m1", "m2", "m3", "m4"]):
        reason_tags.append("near_metro")

    if transit.get("active_alerts"): reason_tags.append("active_alerts")
    if impact_score > 100: reason_tags.append("major_impact")

    return {
        "recommended_mode": recommended_mode,
        "reason_tags": list(set(reason_tags))
    }