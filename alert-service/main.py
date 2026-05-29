"""
Alert Service - Smart Weather Platform
FastAPI microservice for generating weather alerts.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers.alert import router as alert_router

app = FastAPI(
    title="Alert Service",
    description="Generates weather and air quality alerts",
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
    return {"status": "ok", "service": "alert"}

app.include_router(alert_router, prefix="/alert")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
