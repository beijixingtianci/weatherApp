# 智能天气平台 - 后端服务（中文说明）

> 这是 Team 10 分布式系统课程项目的后端代码。
> 由 3 个独立的微服务 + 1 个 Redis 缓存组成。

---

## 一、整体架构（先看这个）

```
前端（刘一然负责的 Next.js）
  │
  │  发送 HTTP 请求
  ▼
┌──────────────────────────────────────────────┐
│              Kubernetes 集群（张洋负责部署）       │
│                                              │
│   ┌─────────────┐  ┌──────────────┐          │
│   │  Redis 缓存  │  │  Ingress 网关 │          │
│   │  (雷波负责)   │  │  (雷波负责)    │          │
│   └──────┬──────┘  └──────┬───────┘          │
│          │                │                   │
│   ┌──────┴────────────────┴───────┐           │
│   │         3 个后端微服务          │           │
│   │  （尤鑫负责开发 = 这份代码）     │           │
│   │                               │           │
│   │  1. weather-service  :8001    │           │
│   │  2. airquality-service:8002   │           │
│   │  3. alert-service    :8003    │           │
│   └───────────────┬───────────────┘           │
└───────────────────┼───────────────────────────┘
                    │
                    │  调用外部 API 获取数据
                    ▼
          OpenWeatherMap API
```

**一句话解释**：前端问后端"首尔天气怎么样"，后端去 OpenWeatherMap 查数据，存一份到 Redis 缓存，然后返回给前端。

---

## 二、项目目录结构

```
backend-code/
│
│  docker-compose.yml    ← Docker 一键启动配置（部署时用）
│  .env                  ← API Key 等环境变量配置
│  README.md             ← 你正在看的这个文件
│  start-all.bat         ← Windows 一键启动脚本
│  stop-all.bat          ← Windows 一键停止脚本
│
├── weather-service/     ← 【服务1】天气服务
│   ├── main.py          ← 服务的入口文件
│   ├── routers/
│   │   └── weather.py   ← 天气查询的具体逻辑（核心代码）
│   ├── requirements.txt ← Python 依赖包列表
│   └── Dockerfile       ← Docker 打包配置（部署时用）
│
├── airquality-service/  ← 【服务2】空气质量服务
│   ├── main.py
│   ├── routers/
│   │   └── air.py       ← 空气质量查询的具体逻辑（核心代码）
│   ├── requirements.txt
│   └── Dockerfile
│
├── alert-service/       ← 【服务3】异常气象警报服务
│   ├── main.py
│   ├── routers/
│   │   └── alert.py     ← 警报生成的具体逻辑（核心代码）
│   ├── requirements.txt
│   └── Dockerfile
│
└── shared/
    └── cache.py         ← 公共的 Redis 工具函数（可选，目前各服务自带）
```

---

## 三、3 个服务分别做什么

### 服务 1：weather-service（天气服务）

**端口**：8001
**API 地址**：`GET /weather?city=Seoul`
**返回数据**：
```json
{
  "temperature": 27,    // 温度（摄氏度）
  "humidity": 54,       // 湿度（百分比）
  "condition": "맑음",   // 天气状况（韩语）
  "windSpeed": 4.6      // 风速（米/秒）
}
```

**工作流程**：
1. 收到请求（比如 `city=Seoul`）
2. 先去 Redis 缓存里找有没有 Seoul 的天气数据
3. **如果有缓存** → 直接返回（快！响应头带 `x-cache: hit`）
4. **如果没有缓存** → 调用 OpenWeatherMap API 查天气，存入 Redis（5分钟过期），然后返回（响应头带 `x-cache: miss`）

**具体代码逻辑**（weather.py）：
- 先调 **Geocoding API**：把城市名 "Seoul" 转成经纬度坐标 (37.56, 126.97)
- 再调 **Current Weather API**：用经纬度查当前天气
- 把英文天气描述翻译成韩语（比如 "clear sky" → "맑음"）

---

### 服务 2：airquality-service（空气质量服务）

**端口**：8002
**API 地址**：`GET /air?city=Seoul`
**返回数据**：
```json
{
  "pm25": 15,    // PM2.5 细颗粒物浓度
  "pm10": 35,    // PM10 可吸入颗粒物浓度
  "aqi": 50      // 空气质量指数（0-500）
}
```

**工作流程**：
和天气服务几乎一样，只是：
- 调用的是 **Air Pollution API** 而不是天气 API
- 缓存时间是 **10 分钟**（空气质量变化更慢，不需要频繁更新）

---

### 服务 3：alert-service（异常气象警报服务）

**端口**：8003
**API 地址**：`GET /alert?city=Seoul`
**返回数据**：
```json
{
  "alerts": [
    {
      "type": "폭염",              // 警报类型
      "message": "폭염 경고: ...",  // 警报消息
      "severity": "danger"          // 严重程度：danger 或 warning
    }
  ],
  "city": "Seoul"
}
```

**工作流程**：
1. 收到请求（比如 `city=Seoul`）
2. 去 Redis 里找 Seoul 的天气和空气质量缓存数据
3. 如果 Redis 里没有，就直接调用 weather-service 和 airquality-service 的 API
4. 根据数据判断是否需要发警报：
   - 温度 >= 35°C → 发"폭염（热浪）"danger 级别警报
   - 温度 <= -10°C → 发"한파（寒潮）"danger 级别警报
   - PM2.5 > 75 → 发"미세먼지（细颗粒物）"danger 级别警报
   - PM2.5 > 35 → 发"미세먼지（细颗粒物）"warning 级别警报
   - 都正常 → 返回空数组 `[]`

**注意**：这个服务 **不调外部 API**，它用其他两个服务的数据来判断。这体现了微服务之间互相调用的设计。

---

## 四、每个文件的作用（详细解释）

### main.py（每个服务都有一个）

```python
# 这是服务的"入口文件"，负责：
# 1. 创建 FastAPI 应用
# 2. 配置 CORS（允许前端跨域访问）
# 3. 添加健康检查接口 /health（K8s 用来判断服务是否存活）
# 4. 加载路由（routers/ 里的代码）
```

**通俗理解**：main.py 就像一个餐厅的大门，负责开门、挂招牌、把客人引到对应的厨师那里。

### routers/ 目录下的文件

```python
# routers/weather.py  → 天气查询的具体逻辑
# routers/air.py      → 空气质量查询的具体逻辑
# routers/alert.py    → 警报生成的具体逻辑
```

**通俗理解**：routers 就是具体的"厨师"，每个厨师负责一道菜。收到请求后，厨师决定是去缓存拿现成的，还是现做（调外部 API）。

### requirements.txt

```
fastapi        # Web 框架，用来创建 API 接口
uvicorn        # 服务器，用来运行 FastAPI 应用
httpx          # HTTP 客户端，用来调用 OpenWeatherMap 的 API
redis          # Redis 客户端，用来连接 Redis 缓存
```

**通俗理解**：就是 pip install 需要安装的包的列表。

### Dockerfile

```
# 用来把代码打包成 Docker 镜像
# 部署到 K8s 的时候张洋需要用这个文件
# 本机测试不需要管它
```

### .env

```
OPENWEATHER_API_KEY=你的API密钥
REDIS_HOST=localhost     # 本机测试用 localhost，K8s 部署时改成 redis
REDIS_PORT=6379
```

**通俗理解**：环境变量配置文件。API Key 之类的敏感信息不应该写死在代码里，所以放在这里。部署时张洋会用 K8s 的 ConfigMap/Secret 来管理。

---

## 五、Redis 缓存是怎么工作的

```
第 1 次查询 Seoul 天气：
  请求 → weather-service → Redis 里没有 → 调 OpenWeatherMap API
       → 拿到数据 → 存到 Redis（key="weather:seoul", 5分钟后过期）
       → 返回给前端（x-cache: miss）

第 2 次查询 Seoul 天气（5分钟内）：
  请求 → weather-service → Redis 里有！→ 直接返回
       → 不调 OpenWeatherMap API（省了时间和请求次数）
       → 返回给前端（x-cache: hit）

5 分钟后再次查询：
  Redis 里的数据过期了 → 重新走第 1 次的流程
```

**为什么要缓存？**
1. **更快**：从 Redis 读数据是毫秒级，调外部 API 要几百毫秒甚至更久
2. **省钱**：OpenWeatherMap 免费计划每分钟只允许 60 次调用
3. **更稳定**：万一外部 API 挂了，缓存的数据还能用

---

## 六、本机运行步骤

### 前提
- 安装了 Python 3.11+
- 安装了 Redis（`E:\redis\redis-server.exe` 双击启动）
- 有 OpenWeatherMap API Key

### 步骤

```bash
# 1. 安装 Python 依赖（只需要做一次）
pip install fastapi uvicorn httpx redis

# 2. 启动天气服务（打开 cmd 窗口）
cd /d E:\WorkBuddyUsed\backend-code\weather-service
set OPENWEATHER_API_KEY=你的API密钥
set REDIS_HOST=localhost
set REDIS_PORT=6379
python -m uvicorn main:app --host 0.0.0.0 --port 8001

# 3. 启动空气质量服务（再开一个 cmd 窗口）
cd /d E:\WorkBuddyUsed\backend-code\airquality-service
set OPENWEATHER_API_KEY=你的API密钥
set REDIS_HOST=localhost
set REDIS_PORT=6379
python -m uvicorn main:app --host 0.0.0.0 --port 8002

# 4. 启动警报服务（再开一个 cmd 窗口）
cd /d E:\WorkBuddyUsed\backend-code\alert-service
set REDIS_HOST=localhost
set REDIS_PORT=6379
python -m uvicorn main:app --host 0.0.0.0 --port 8003

# 5. 浏览器测试
http://localhost:8001/weather?city=Seoul    # 天气
http://localhost:8002/air?city=Seoul        # 空气质量
http://localhost:8003/alert?city=Seoul      # 警报
http://localhost:8001/docs                  # Swagger API 文档（可交互测试）
```

---

## 七、用到的技术栈

| 技术 | 是什么 | 在项目里的作用 |
|------|--------|--------------|
| Python | 编程语言 | 写后端逻辑 |
| FastAPI | Web 框架 | 创建 API 接口，处理请求和响应 |
| Uvicorn | ASGI 服务器 | 运行 FastAPI 应用，监听端口 |
| httpx | HTTP 客户端 | 调用 OpenWeatherMap 的外部 API |
| Redis | 内存数据库 | 缓存天气和空气质量数据，加快响应速度 |
| Docker | 容器化工具 | 把代码打包成容器，方便部署到 K8s |

---

## 八、和队友的对接

| 队友 | 需要给他什么 | 他需要做什么 |
|------|------------|------------|
| 刘一然（前端） | 告诉他 3 个 API 的地址和数据格式 | 前端调用这 3 个 API 展示数据 |
| 张洋（K8s） | backend-code 文件夹（含 Dockerfile） | 写 K8s yaml 部署到集群 |
| 雷波（基础设施） | 告诉他 Redis 的配置方式 | 配置 Ingress 网络、CI/CD |

---

## 九、常见问题

**Q: 为什么有 3 个独立的服务，而不是 1 个？**
A: 这是微服务架构的核心思想。每个服务独立开发、独立部署、互不影响。比如天气服务挂了，空气质量和警报还能用。

**Q: Alert 服务怎么拿到天气和空气质量的数据？**
A: 两种方式：1) 从 Redis 缓存直接读（最快）；2) 如果缓存里没有，就发 HTTP 请求去调 weather-service 和 airquality-service 的 API。

**Q: x-cache 响应头有什么用？**
A: 前端可以根据这个头来判断数据是从缓存返回的还是实时查的，方便做 UI 提示（比如显示"数据已缓存"）。
