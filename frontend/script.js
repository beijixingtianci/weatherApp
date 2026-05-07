// 백엔드 서비스 주소 (K8s 배포 시에는 Service 이름으로 변경)
const API_BASE = "http://localhost:8000";

async function getWeather() {
  const city = document.getElementById("cityInput").value.trim();
  const resultDiv = document.getElementById("result");
  if (!city) {
    resultDiv.innerText = "도시 이름을 입력하세요.";
    return;
  }
  resultDiv.innerText = "조회 중...";
  try {
    const resp = await fetch(`${API_BASE}/api/weather?city=${encodeURIComponent(city)}`);
    const data = await resp.json();
    if (data.error) {
      resultDiv.innerText = `오류: ${data.error}`;
    } else {
      resultDiv.innerHTML = `
        <strong>${data.city}</strong><br>
        🌡️ 온도: ${data.temperature}°C<br>
        ☁️ 날씨: ${data.description}<br>
        💧 습도: ${data.humidity}%<br>
        💨 풍속: ${data.wind_speed} m/s
      `;
    }
  } catch (err) {
    resultDiv.innerText = "네트워크 오류가 발생했습니다.";
  }
}