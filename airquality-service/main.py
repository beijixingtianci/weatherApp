"""
AirQuality Service - Smart Weather Platform
FastAPI microservice for fetching air quality data.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers.air import router as air_router

app = FastAPI(
    title="AirQuality Service",
    description="Provides PM2.5, PM10, AQI data with Redis caching",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
async def health_check():
    return {"status": "ok", "service": "airquality"}

app.include_router(air_router, prefix="/air")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
