"""
Weather Router - GET /weather?city=Seoul
Fetches weather from OpenWeatherMap with Redis caching.
"""

import os
import json
import httpx
import redis.asyncio as redis
from fastapi import APIRouter, Query, HTTPException
from fastapi.responses import JSONResponse
from typing import Optional

router = APIRouter()

# Config
OPENWEATHER_API_KEY = os.environ.get("OPENWEATHER_API_KEY", "")
REDIS_HOST = os.environ.get("REDIS_HOST", "redis")
REDIS_PORT = int(os.environ.get("REDIS_PORT", "6379"))
CACHE_TTL = int(os.environ.get("CACHE_TTL", "300"))  # 5 minutes

# Weather condition mapping (English -> Korean)
WEATHER_CONDITIONS = {
    "clear": "맑음",
    "clear sky": "맑음",
    "few clouds": "구름조금",
    "scattered clouds": "구름조금",
    "broken clouds": "흐림",
    "overcast clouds": "흐림",
    "clouds": "흐림",
    "shower rain": "비",
    "rain": "비",
    "light rain": "비",
    "moderate rain": "비",
    "heavy rain": "비",
    "thunderstorm": "천둥번개",
    "snow": "눈",
    "light snow": "눈",
    "mist": "안개",
    "fog": "안개",
    "haze": "안개",
}


def translate_condition(english: str) -> str:
    """Translate English weather condition to Korean."""
    english_lower = english.lower()
    for key, value in WEATHER_CONDITIONS.items():
        if key in english_lower:
            return value
    return "흐림"


def get_redis_client() -> redis.Redis:
    """Create Redis client."""
    return redis.Redis(
        host=REDIS_HOST,
        port=REDIS_PORT,
        decode_responses=True,
    )


async def get_cached_weather(city: str) -> Optional[dict]:
    """Fetch weather from Redis cache."""
    try:
        r = get_redis_client()
        key = f"weather:{city.lower()}"
        cached = await r.get(key)
        await r.close()
        if cached:
            return json.loads(cached)
    except Exception:
        pass  # Redis failure = fallback to API
    return None


async def set_cached_weather(city: str, data: dict):
    """Store weather data in Redis with TTL."""
    try:
        r = get_redis_client()
        key = f"weather:{city.lower()}"
        await r.setex(key, CACHE_TTL, json.dumps(data))
        await r.close()
    except Exception:
        pass  # Cache failure = non-fatal


async def fetch_weather_from_api(city: str) -> dict:
    """
    Fetch weather from OpenWeatherMap API.
    Uses Geocoding API to get lat/lon, then Current Weather API.
    """
    if not OPENWEATHER_API_KEY:
        raise HTTPException(status_code=500, detail="OPENWEATHER_API_KEY not configured")

    async with httpx.AsyncClient(timeout=10.0) as client:
        # Step 1: Geocoding - city name -> lat, lon
        geo_url = (
            f"https://api.openweathermap.org/geo/1.0/direct"
            f"?q={city}&limit=1&appid={OPENWEATHER_API_KEY}"
        )
        geo_resp = await client.get(geo_url)
        if geo_resp.status_code != 200:
            raise HTTPException(status_code=502, detail="Geocoding API error")

        geo_data = geo_resp.json()
        if not geo_data:
            raise HTTPException(status_code=404, detail=f"City '{city}' not found")

        lat = geo_data[0]["lat"]
        lon = geo_data[0]["lon"]

        # Step 2: Current Weather
        weather_url = (
            f"https://api.openweathermap.org/data/2.5/weather"
            f"?lat={lat}&lon={lon}&appid={OPENWEATHER_API_KEY}&units=metric"
        )
        weather_resp = await client.get(weather_url)
        if weather_resp.status_code != 200:
            raise HTTPException(status_code=502, detail="Weather API error")

        weather_data = weather_resp.json()

    # Extract relevant fields
    return {
        "temperature": round(weather_data["main"]["temp"]),
        "humidity": weather_data["main"]["humidity"],
        "condition": translate_condition(weather_data["weather"][0]["description"]),
        "windSpeed": round(weather_data["wind"]["speed"], 1),
    }


@router.get("")
async def get_weather(city: str = Query(..., description="City name (e.g., Seoul)")):
    """
    Get current weather for a city.
    Returns cached data if available, otherwise fetches from OpenWeatherMap.
    """
    # Validate input
    if not city or not city.strip():
        raise HTTPException(status_code=400, detail="City parameter is required")

    city = city.strip()

    # Try cache first
    cached = await get_cached_weather(city)
    if cached:
        headers = {"x-cache": "hit"}
        return JSONResponse(content=cached, headers=headers)

    # Fetch from API
    try:
        data = await fetch_weather_from_api(city)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch weather: {str(e)}")

    # Cache the result
    await set_cached_weather(city, data)

    # Return with cache miss header
    headers = {"x-cache": "miss"}
    return JSONResponse(content=data, headers=headers)
