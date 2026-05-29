"""
Weather Service - Smart Weather Platform
FastAPI microservice for fetching current weather data.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers.weather import router as weather_router

app = FastAPI(
    title="Weather Service",
    description="Provides current weather data with Redis caching",
    version="1.0.0",
)

# CORS - allow frontend to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Health check endpoint (for K8s probe)
@app.get("/health")
async def health_check():
    return {"status": "ok", "service": "weather"}

# Include weather router
app.include_router(weather_router, prefix="/weather")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
