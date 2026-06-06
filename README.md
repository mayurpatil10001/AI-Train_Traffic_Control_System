<div align="center">

# 🚆 Railway Traffic Control AI

### AI-powered real-time railway traffic management & delay prediction system

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![WebSocket](https://img.shields.io/badge/WebSocket-Real--time-FF6B35?style=for-the-badge)]()
[![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-ORM-D71F00?style=for-the-badge)]()
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge)](LICENSE)

<br/>

> **Indian Railways handles 23 million passengers daily.**  
> This system uses AI to keep every one of them on time.

<br/>

![Railway Control Banner](https://via.placeholder.com/1000x400/0d1117/00bfa5?text=Railway+Traffic+Control+AI+%7C+Real-time+Management)

</div>

---

## 📌 Table of Contents

- [📖 Overview](#-overview)
- [✨ Features](#-features)
- [🏗️ System Architecture](#️-system-architecture)
- [🛠️ Tech Stack](#️-tech-stack)
- [🚀 Getting Started](#-getting-started)
- [📡 API Reference](#-api-reference)
- [🤖 AI Models](#-ai-models)
- [📊 Real-time WebSocket](#-real-time-websocket)
- [📁 Project Structure](#-project-structure)
- [🤝 Contributing](#-contributing)
- [📄 License](#-license)

---

## 📖 Overview

**Railway Traffic Control AI** is a production-grade backend system for managing railway traffic in real time. It combines **async FastAPI**, **ML-based prediction models**, and **WebSocket streaming** to deliver live train tracking, intelligent delay forecasting, and automated signal management across multiple tracks.

Built for scale — the system runs background AI monitoring continuously, retrains models automatically, and broadcasts live updates to all connected clients simultaneously.

---

## ✨ Features

| Feature | Description |
|---|---|
| 🚆 **Live Train Tracking** | Real-time position updates via background async tasks |
| 🧠 **AI Delay Prediction** | ML model predicts delays using time, traffic density & train type |
| 🚦 **Congestion Forecasting** | Track-level congestion prediction with risk scoring |
| 📡 **WebSocket Streaming** | Real-time broadcasts to all connected dashboard clients |
| 🔄 **Auto Model Retraining** | AI models retrain automatically on configurable intervals |
| 🚨 **Intelligent Alerting** | High/Critical risk trains trigger instant broadcast alerts |
| 📊 **System Metrics API** | Live throughput, delay averages & on-time percentages |
| 🔐 **JWT Authentication** | Secure token-based auth for all API endpoints |
| 🗄️ **Multi-track Management** | Tracks, signals, train types & priority routing |
| 🏥 **Health Check Endpoint** | Database + AI service status monitoring |

---

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     CLIENT LAYER                                │
│  Control Dashboard (Browser)  ←→  WebSocket /ws/{user_id}      │
└─────────────────────────────────────────────────────────────────┘
                              ↕ HTTP / WebSocket
┌─────────────────────────────────────────────────────────────────┐
│                     FASTAPI BACKEND                             │
│                                                                 │
│  ┌─────────────┐  ┌──────────┐  ┌─────────┐  ┌─────────────┐  │
│  │ /api/auth   │  │ /trains  │  │ /tracks │  │  /signals   │  │
│  │ /api/predict│  │ /health  │  │ /metrics│  │  /analytics │  │
│  └─────────────┘  └──────────┘  └─────────┘  └─────────────┘  │
│                                                                 │
│  ┌───────────────────────┐  ┌──────────────────────────────┐   │
│  │  ConnectionManager    │  │   Background Tasks            │   │
│  │  (WebSocket Pool)     │  │   • background_train_updates  │   │
│  │  • active_connections │  │   • background_ai_monitoring  │   │
│  │  • user_connections   │  │   • Auto model retraining     │   │
│  └───────────────────────┘  └──────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
                              ↕
┌───────────────────────────┐    ┌────────────────────────────────┐
│      AI SERVICE            │    │       DATABASE SERVICE          │
│  • Delay prediction model  │    │  • SQLAlchemy ORM              │
│  • Congestion prediction   │    │  • Train / Track / Signal      │
│  • Risk level scoring      │    │    models                      │
│  • Auto-retraining loop    │    │  • Session management          │
└───────────────────────────┘    └────────────────────────────────┘
```

---

## 🛠️ Tech Stack

<div align="center">

| Layer | Technology |
|---|---|
| **API Framework** | FastAPI (async/await) |
| **Real-time** | WebSocket, asyncio background tasks |
| **ORM** | SQLAlchemy |
| **Database** | PostgreSQL / SQLite |
| **AI / ML** | Scikit-learn (delay & congestion models) |
| **Auth** | JWT tokens |
| **Server** | Uvicorn (ASGI) |
| **Logging** | Python logging with configurable levels |

</div>

---

## 🚀 Getting Started

### Prerequisites

```bash
Python 3.10+
PostgreSQL (or SQLite for development)
```

### 1. Clone the Repository

```bash
git clone https://github.com/mayurpatil10001/railway-traffic-control-ai.git
cd railway-traffic-control-ai
```

### 2. Create Virtual Environment

```bash
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment

Create a `.env` file:

```env
# App
APP_NAME=Railway Traffic Control AI
APP_VERSION=1.0.0
DEBUG=True
HOST=0.0.0.0
PORT=8000
LOG_LEVEL=INFO

# Database
DATABASE_URL=sqlite:///./railway.db
# DATABASE_URL=postgresql://user:password@localhost/railway_db

# Security
SECRET_KEY=your-secret-key-here
JWT_ALGORITHM=HS256
JWT_EXPIRY_HOURS=24

# AI Settings
AI_RETRAIN_INTERVAL=3600     # Retrain every hour
UPDATE_INTERVAL=5            # Train position update every 5 seconds

# CORS
CORS_ORIGINS=["http://localhost:3000","http://localhost:8000"]
```

### 5. Start the Server

```bash
uvicorn src.main:app --reload --port 8000
```

| Endpoint | URL |
|---|---|
| **Dashboard** | http://localhost:8000 |
| **Swagger API Docs** | http://localhost:8000/api/docs |
| **ReDoc** | http://localhost:8000/api/redoc |
| **Health Check** | http://localhost:8000/api/health |

---

## 📡 API Reference

### System

```
GET  /api/health              → Service health (DB + AI status)
GET  /api/system/metrics      → Live train stats & performance KPIs
```

### Trains

```
GET  /api/trains              → List all trains
GET  /api/trains/{id}         → Get train details
POST /api/trains              → Add new train
PUT  /api/trains/{id}         → Update train
```

### Tracks & Signals

```
GET  /api/tracks              → All track statuses
GET  /api/signals             → All signal states
PUT  /api/signals/{id}        → Update signal state
```

### AI Predictions

```
POST /api/predict/delay       → Predict train delay
POST /api/predict/congestion  → Predict track congestion
```

### Analytics

```
GET  /api/analytics           → Performance analytics dashboard data
```

### WebSocket

```
WS   /ws/{user_id}            → Real-time updates stream
```

---

## 🤖 AI Models

### Delay Prediction Model

**Input Features:**

| Feature | Description |
|---|---|
| `hour` | Current hour (0–23) |
| `day_of_week` | Day of week (0=Monday) |
| `train_type` | Express=0, Local=1, Freight=2, Special=3 |
| `priority` | Train priority level |
| `speed` | Current speed (km/h) |
| `traffic_density` | Track traffic density (0.0–1.0) |
| `track_congestion` | Track congestion level (0.0–1.0) |

**Output:**
```json
{
  "predicted_delay_minutes": 12.5,
  "risk_level": "High",
  "confidence": 0.87
}
```

**Risk Levels:**

| Level | Delay Range | Action |
|---|---|---|
| 🟢 Low | 0–5 min | No action |
| 🟡 Medium | 5–15 min | Monitor |
| 🔴 High | 15–30 min | Alert broadcast |
| 🚨 Critical | >30 min | Immediate intervention |

### Congestion Prediction Model

Predicts track-level congestion using train density, time of day, and historical patterns. High/Critical risk trains trigger automatic WebSocket alerts to all connected clients.

### Auto-Retraining

```python
# Runs every AI_RETRAIN_INTERVAL seconds
async def background_ai_monitoring():
    if time_since_training > settings.ai_retrain_interval:
        await ai_service.train_models()  # Retrain automatically
```

---

## 📊 Real-time WebSocket

Connect to `/ws/{user_id}` for a live stream of train updates and AI alerts.

### Message Types

**Train Position Update** (every 5 seconds):
```json
{
  "type": "train_update",
  "timestamp": "2026-06-06T10:32:01",
  "trains": [
    {
      "train_id": "EXP-001",
      "position": 142.5,
      "speed": 110,
      "status": "Running",
      "delay": 3,
      "track_id": "TRACK-A"
    }
  ]
}
```

**AI Alert** (on High/Critical risk):
```json
{
  "type": "ai_alert",
  "timestamp": "2026-06-06T10:33:15",
  "train_id": "EXP-001",
  "alert": "High delay risk detected for EXP-001",
  "prediction": {
    "predicted_delay_minutes": 22.5,
    "risk_level": "High",
    "confidence": 0.91
  }
}
```

**Client Messages:**
```json
{ "type": "ping" }                              → { "type": "pong" }
{ "type": "subscribe", "stream": "alerts" }    → subscription_confirmed
```

---

## 📁 Project Structure

```
railway-traffic-control-ai/
│
├── src/
│   ├── main.py                    # FastAPI app + WebSocket + background tasks
│   ├── config/
│   │   └── settings.py            # Environment configuration
│   ├── models/
│   │   ├── train.py               # Train SQLAlchemy model
│   │   ├── track.py               # Track model
│   │   └── signal.py              # Signal model
│   ├── api/
│   │   ├── auth.py                # JWT authentication routes
│   │   ├── trains.py              # Train CRUD endpoints
│   │   ├── tracks.py              # Track management
│   │   ├── signals.py             # Signal control
│   │   └── analytics.py          # Analytics endpoints
│   └── services/
│       ├── database_service.py    # SQLAlchemy session management
│       └── ai_service.py          # ML models (delay + congestion)
│
├── frontend/
│   └── index.html                 # Control dashboard UI
│
├── requirements.txt
├── .env.example
└── README.md
```

---

## 🤝 Contributing

Contributions welcome!

```bash
git checkout -b feature/your-feature
git commit -m "feat: add your feature"
git push origin feature/your-feature
# Open a Pull Request
```

**Ideas for contributions:**
- GTFS (General Transit Feed Spec) data integration
- Reinforcement learning for signal optimization
- Mobile dashboard with React Native
- Docker + Kubernetes deployment manifests
- Integration with Indian Railways NTES API

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

---

<div align="center">

**Built with ❤️ by [Mayur Patil](https://github.com/mayurpatil10001)**

⭐ Star this repo if it impressed you!

</div>
