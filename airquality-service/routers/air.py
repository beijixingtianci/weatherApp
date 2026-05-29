"""
AirQuality Router - GET /air?city=Seoul
Fetches air quality from OpenWeatherMap Air Pollution API with Redis caching.
"""

import os
import json
import httpx
import redis.asyncio as redis
from fastapi import APIRouter, Query, HTTPException
from fastapi.responses import JSONResponse
from typing import Optional

router = APIRouter()

OPENWEATHER_API_KEY = os.environ.get("OPENWEATHER_API_KEY", "")
REDIS_HOST = os.environ.get("REDIS_HOST", "redis")
REDIS_PORT = int(os.environ.get("REDIS_PORT", "6379"))
CACHE_TTL = int(os.environ.get("CACHE_TTL", "600"))  # 10 minutes (air quality changes slower)


def get_redis_client() -> redis.Redis:
    return redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)


async def get_cached_air(city: str) -> Optional[dict]:
    try:
        r = get_redis_client()
        key = f"air:{city.lower()}"
        cached = await r.get(key)
        await r.close()
        if cached:
            return json.loads(cached)
    except Exception:
        pass
    return None


async def set_cached_air(city: str, data: dict):
    try:
        r = get_redis_client()
        key = f"air:{city.lower()}"
        await r.setex(key, CACHE_TTL, json.dumps(data))
        await r.close()
    except Exception:
        pass


async def fetch_air_from_api(city: str) -> dict:
    """
    Fetch air quality from OpenWeatherMap Air Pollution API.
    Uses Geocoding API to get lat/lon, then Air Pollution API.
    """
    if not OPENWEATHER_API_KEY:
        raise HTTPException(status_code=500, detail="OPENWEATHER_API_KEY not configured")

    async with httpx.AsyncClient(timeout=10.0) as client:
        # Step 1: Geocoding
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

        # Step 2: Air Pollution Current Data
        air_url = (
            f"https://api.openweathermap.org/data/2.5/air_pollution"
            f"?lat={lat}&lon={lon}&appid={OPENWEATHER_API_KEY}"
        )
        air_resp = await client.get(air_url)
        if air_resp.status_code != 200:
            raise HTTPException(status_code=502, detail="Air quality API error")

        air_data = air_resp.json()

    components = air_data["list"][0]["components"]
    aqi = air_data["list"][0]["main"]["aqi"]  # 1=Good, 2=Fair, 3=Moderate, 4=Poor, 5=Very Poor

    return {
        "pm25": round(components.get("pm2_5", 0)),
        "pm10": round(components.get("pm10", 0)),
        "aqi": aqi * 50,  # Scale to 0-500 range
    }


@router.get("")
async def get_air_quality(city: str = Query(..., description="City name (e.g., Seoul)")):
    if not city or not city.strip():
        raise HTTPException(status_code=400, detail="City parameter is required")

    city = city.strip()

    # Try cache
    cached = await get_cached_air(city)
    if cached:
        headers = {"x-cache": "hit"}
        return JSONResponse(content=cached, headers=headers)

    # Fetch from API
    try:
        data = await fetch_air_from_api(city)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch air quality: {str(e)}")

    # Cache the result
    await set_cached_air(city, data)

    headers = {"x-cache": "miss"}
    return JSONResponse(content=data, headers=headers)
