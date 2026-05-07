# Kubernetes 기반 날씨 조회 시스템

OpenWeatherMap API를 활용한 마이크로서비스 아키텍처(MSA) 기반 날씨 조회 웹 애플리케이션입니다.
프론트엔드(HTML/JS)와 백엔드(FastAPI)를 분리하고, Docker 컨테이너로 패키징하여 Kubernetes(Minikube)에 배포합니다.

## 기술 스택
- **Frontend**: HTML, JavaScript (Nginx 서빙)
- **Backend**: Python, FastAPI
- **Containerization**: Docker
- **Orchestration**: Kubernetes (Minikube)
- **External API**: OpenWeatherMap API

## 프로젝트 구조

weather-app/
├── backend/ # FastAPI 백엔드 서비스
├── frontend/ # 정적 웹 페이지 (Nginx)
├── k8s/ # Kubernetes 매니페스트
└── docs/ # 문서 (제안서 등)


## 로컬 실행 방법
### 백엔드
```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload

프론트엔드
브라우저에서 frontend/index.html을 직접 열거나, Nginx Docker 컨테이너로 실행 가능합니다.

환경 변수
OPENWEATHER_API_KEY: OpenWeatherMap API 키 (필수)

.env 파일을 생성하거나 Kubernetes Secret으로 주입하세요.

팀원
유일연: 프론트엔드
유흠: 백엔드
장양: Kubernetes 배포
레이보: Docker 컨테이너화


### 4. `backend/main.py` 
```python
import os
import httpx
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

# CORS 설정 (프론트엔드에서의 API 호출 허용)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY", "")
BASE_URL = "https://api.openweathermap.org/data/2.5/weather"

@app.get("/api/weather")
async def get_weather(city: str = Query(..., description="도시 이름 (영문)")):
    if not OPENWEATHER_API_KEY:
        return {"error": "API 키가 설정되지 않았습니다."}
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.get(
                BASE_URL,
                params={
                    "q": city,
                    "appid": OPENWEATHER_API_KEY,
                    "units": "metric",
                    "lang": "kr"
                },
                timeout=10.0
            )
            resp.raise_for_status()
            data = resp.json()
            return {
                "city": data["name"],
                "temperature": data["main"]["temp"],
                "description": data["weather"][0]["description"],
                "humidity": data["main"]["humidity"],
                "wind_speed": data["wind"]["speed"]
            }
        except httpx.HTTPStatusError as e:
            return {"error": f"외부 API 오류: {e.response.status_code}"}
        except Exception as e:
            return {"error": str(e)}

@app.get("/health")
def health():
    return {"status": "ok"}