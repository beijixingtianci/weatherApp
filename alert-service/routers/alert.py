"""
Alert Router - GET /alert?city=Seoul
Generates alerts based on weather and air quality data from Redis cache.
"""

import os
import json
import httpx
import redis.asyncio as redis
from fastapi import APIRouter, Query, HTTPException
from fastapi.responses import JSONResponse
from typing import List, Optional

router = APIRouter()

REDIS_HOST = os.environ.get("REDIS_HOST", "redis")
REDIS_PORT = int(os.environ.get("REDIS_PORT", "6379"))

# URL patterns to fetch data from other services
# These will be resolved through K8s Service DNS names
WEATHER_SERVICE_URL = os.environ.get("WEATHER_SERVICE_URL", "http://localhost:8001/weather")
AIR_SERVICE_URL = os.environ.get("AIR_SERVICE_URL", "http://localhost:8002/air")


def get_redis_client() -> redis.Redis:
    return redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)


async def get_cached_weather(city: str) -> Optional[dict]:
    try:
        r = get_redis_client()
        key = f"weather:{city.lower()}"
        cached = await r.get(key)
        await r.close()
        if cached:
            return json.loads(cached)
    except Exception:
        pass
    return None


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


async def fetch_weather_direct(city: str) -> Optional[dict]:
    """Fallback: fetch from Weather Service directly."""
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(f"{WEATHER_SERVICE_URL}?city={city}")
            if resp.status_code == 200:
                return resp.json()
    except Exception:
        pass
    return None


async def fetch_air_direct(city: str) -> Optional[dict]:
    """Fallback: fetch from AirQuality Service directly."""
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(f"{AIR_SERVICE_URL}?city={city}")
            if resp.status_code == 200:
                return resp.json()
    except Exception:
        pass
    return None


def generate_alerts(weather: Optional[dict], air: Optional[dict]) -> List[dict]:
    """
    Generate alerts based on weather and air quality data.
    Rules:
      - temperature >= 35: heat wave (danger)
      - temperature <= -10: cold wave (danger)
      - pm25 > 75: very bad air quality (danger)
      - pm25 > 35: bad air quality (warning)
    """
    alerts = []

    if weather:
        temp = weather.get("temperature", 0)
        if temp >= 35:
            alerts.append({
                "type": "폭염",
                "message": f"폭염 경고: 낮 최고기온 {temp}C 예상",
                "severity": "danger"
            })
        elif temp <= -10:
            alerts.append({
                "type": "한파",
                "message": f"한파 경고: 최저기온 {temp}C 예상",
                "severity": "danger"
            })

    if air:
        pm25 = air.get("pm25", 0)
        if pm25 > 75:
            alerts.append({
                "type": "미세먼지",
                "message": "미세먼지 매우나쁨: 외출 자제 권장",
                "severity": "danger"
            })
        elif pm25 > 35:
            alerts.append({
                "type": "미세먼지",
                "message": "미세먼지 나쁨: 외출 시 마스크 착용 권장",
                "severity": "warning"
            })

    return alerts


@router.get("")
async def get_alerts(city: str = Query(..., description="City name (e.g., Seoul)")):
    if not city or not city.strip():
        raise HTTPException(status_code=400, detail="City parameter is required")

    city = city.strip()

    # Try to get data from Redis cache first
    weather = await get_cached_weather(city)
    air = await get_cached_air(city)

    # Cache hit tracking
    cached_any = bool(weather or air)

    # Fallback: fetch from other services directly
    if not weather:
        weather = await fetch_weather_direct(city)
    if not air:
        air = await fetch_air_direct(city)

    # Generate alerts
    alerts = generate_alerts(weather, air)

    data = {
        "alerts": alerts,
        "city": city
    }

    headers = {"x-cache": "hit" if cached_any else "miss"}
    return JSONResponse(content=data, headers=headers)
