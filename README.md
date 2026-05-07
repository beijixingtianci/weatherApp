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
- weather-app/
- backend/FastAPI 백엔드 서비스
- frontend/정적 웹 페이지 (Nginx)
- k8s/Kubernetes 매니페스


## ⚙️ 로컬 실행 방법

### 사전 준비
- Python 3.10 이상
- Node.js (선택, 프론트엔드 정적 서빙 시)
- OpenWeatherMap API 키 ([발급받기](https://openweathermap.org/api))

### 1. 환경 변수 설정
프로젝트 루트에 `.env` 파일을 생성하고 API 키를 입력합니다.
```bash
cp .env.example .env
# .env 파일을 열어 OPENWEATHER_API_KEY 값을 실제 키로 변경
```

### 2. 백엔드 실행
```
cd backend
pip install -r requirements.txt
uvicorn main:app --reload
```
백엔드 서버가 http://localhost:8000 에서 실행됩니다.  
API 문서는 http://localhost:8000/docs 에서 확인할 수 있습니다.


### 3. 프론트엔드 실행
- 브라우저에서 frontend/index.html을 직접 열거나, Nginx Docker 컨테이너로 실행 가능합니다.


## 팀원
| 姓名 | 角色 |
|------|------|
| 유흠 | 백엔드 |
| 유일연 | 프론트엔드 |
| 장양 | Kubernetes 배포 |
| 레이보 | Docker 컨테이너화 |


