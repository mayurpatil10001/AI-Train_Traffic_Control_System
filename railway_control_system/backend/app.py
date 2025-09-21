from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session
import asyncio
import json
import logging
from typing import List, Dict
from datetime import datetime
import uvicorn

from .config.settings import settings
from .services.database_service import db_service, get_db
from .services.ai_service import ai_service
from .api import auth, trains, tracks, signals, analytics
from .models.train import Train, TrainResponse

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []
        self.user_connections: Dict[str, WebSocket] = {}

    async def connect(self, websocket: WebSocket, user_id: str = "anonymous"):
        await websocket.accept()
        self.active_connections.append(websocket)
        self.user_connections[user_id] = websocket
        logger.info(f"WebSocket connected: {user_id}")

    def disconnect(self, websocket: WebSocket, user_id: str = "anonymous"):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        if user_id in self.user_connections:
            del self.user_connections[user_id]
        logger.info(f"WebSocket disconnected: {user_id}")

    async def send_personal_message(self, message: str, websocket: WebSocket):
        try:
            await websocket.send_text(message)
        except Exception as e:
            logger.error(f"Error sending personal message: {e}")

    async def broadcast(self, message: str):
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except Exception as e:
                logger.error(f"Error broadcasting message: {e}")
                disconnected.append(connection)
        
        # Remove disconnected connections
        for conn in disconnected:
            if conn in self.active_connections:
                self.active_connections.remove(conn)

# Initialize FastAPI app
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Advanced AI-powered Railway Traffic Control System with Multi-Track Support",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Connection manager for WebSocket connections
manager = ConnectionManager()

# Include API routers
app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(trains.router, prefix="/api/trains", tags=["Trains"])
app.include_router(tracks.router, prefix="/api/tracks", tags=["Tracks"])
app.include_router(signals.router, prefix="/api/signals", tags=["Signals"])
app.include_router(analytics.router, prefix="/api/analytics", tags=["Analytics"])

# Mount static files
app.mount("/static", StaticFiles(directory="frontend"), name="static")

@app.on_event("startup")
async def startup_event():
    """Initialize the application on startup"""
    logger.info("Starting Railway Control System...")
    
    try:
        # Create database tables
        db_service.create_tables()
        
        # Initialize default data
        db_service.initialize_default_data()
        
        # Start background tasks
        asyncio.create_task(background_train_updates())
        asyncio.create_task(background_ai_monitoring())
        
        logger.info("Application started successfully")
        
    except Exception as e:
        logger.error(f"Error during startup: {e}")
        raise

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on application shutdown"""
    logger.info("Shutting down Railway Control System...")

@app.get("/", response_class=HTMLResponse)
async def read_root():
    """Serve the main HTML page"""
    try:
        with open("frontend/index.html", "r") as f:
            html_content = f.read()
        return HTMLResponse(content=html_content)
    except FileNotFoundError:
        return HTMLResponse(content="<h1>Railway Control System</h1><p>Frontend not found</p>")

@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    db_status = db_service.health_check()
    ai_status = ai_service.is_trained
    
    return {
        "status": "healthy" if db_status and ai_status else "degraded",
        "timestamp": datetime.now().isoformat(),
        "services": {
            "database": "online" if db_status else "offline",
            "ai_service": "trained" if ai_status else "not_trained"
        },
        "version": settings.app_version
    }

@app.get("/api/system/metrics")
async def get_system_metrics(db: Session = Depends(get_db)):
    """Get real-time system metrics"""
    try:
        # Get train statistics
        total_trains = db.query(Train).count()
        running_trains = db.query(Train).filter(Train.status == "Running").count()
        completed_trains = db.query(Train).filter(Train.status == "Completed").count()
        delayed_trains = db.query(Train).filter(Train.delay > 0).count()
        
        # Calculate average delay
        avg_delay_result = db.query(Train.delay).all()
        avg_delay = sum([r[0] for r in avg_delay_result]) / len(avg_delay_result) if avg_delay_result else 0
        
        # Get AI model info
        ai_info = ai_service.get_model_info()
        
        return {
            "trains": {
                "total": total_trains,
                "running": running_trains,
                "completed": completed_trains,
                "delayed": delayed_trains
            },
            "performance": {
                "avg_delay": round(avg_delay, 2),
                "throughput": round((completed_trains / total_trains) * 100, 1) if total_trains > 0 else 0,
                "on_time_percentage": round(((total_trains - delayed_trains) / total_trains) * 100, 1) if total_trains > 0 else 100
            },
            "ai": ai_info,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error getting system metrics: {e}")
        raise HTTPException(status_code=500, detail="Error retrieving system metrics")

@app.websocket("/ws/{user_id}")
async def websocket_endpoint(websocket: WebSocket, user_id: str):
    """WebSocket endpoint for real-time updates"""
    await manager.connect(websocket, user_id)
    try:
        while True:
            # Wait for messages from client
            data = await websocket.receive_text()
            message_data = json.loads(data)
            
            # Handle different message types
            if message_data.get("type") == "ping":
                await manager.send_personal_message(
                    json.dumps({"type": "pong", "timestamp": datetime.now().isoformat()}),
                    websocket
                )
            elif message_data.get("type") == "subscribe":
                # Handle subscription to specific data streams
                await manager.send_personal_message(
                    json.dumps({"type": "subscription_confirmed", "stream": message_data.get("stream")}),
                    websocket
                )
            
    except WebSocketDisconnect:
        manager.disconnect(websocket, user_id)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        manager.disconnect(websocket, user_id)

@app.post("/api/predict/delay")
async def predict_train_delay(features: Dict):
    """Predict train delay using AI model"""
    try:
        prediction = ai_service.predict_delay(features)
        return prediction
    except Exception as e:
        logger.error(f"Error predicting delay: {e}")
        raise HTTPException(status_code=500, detail="Error predicting delay")

@app.post("/api/predict/congestion")
async def predict_track_congestion(features: Dict):
    """Predict track congestion using AI model"""
    try:
        prediction = ai_service.predict_congestion(features)
        return prediction
    except Exception as e:
        logger.error(f"Error predicting congestion: {e}")
        raise HTTPException(status_code=500, detail="Error predicting congestion")

async def background_train_updates():
    """Background task to update train positions and send real-time updates"""
    while True:
        try:
            # Get database session
            with db_service.get_session_context() as db:
                # Update train positions (simplified logic)
                running_trains = db.query(Train).filter(Train.status == "Running").all()
                
                for train in running_trains:
                    # Simple position update logic
                    speed_km_per_second = train.speed / 3600
                    position_change = speed_km_per_second * settings.update_interval
                    
                    if train.direction == "UP":
                        train.current_position += position_change
                        if train.current_position >= train.destination:
                            train.status = "Completed"
                            train.current_position = train.destination
                    else:
                        train.current_position -= position_change
                        if train.current_position <= train.destination:
                            train.status = "Completed"
                            train.current_position = train.destination
                
                db.commit()
                
                # Broadcast updates to connected clients
                update_data = {
                    "type": "train_update",
                    "timestamp": datetime.now().isoformat(),
                    "trains": [
                        {
                            "train_id": train.train_id,
                            "position": train.current_position,
                            "speed": train.speed,
                            "status": train.status,
                            "delay": train.delay,
                            "track_id": train.track_id
                        }
                        for train in running_trains
                    ]
                }
                
                await manager.broadcast(json.dumps(update_data))
                
        except Exception as e:
            logger.error(f"Error in background train updates: {e}")
        
        await asyncio.sleep(settings.update_interval)

async def background_ai_monitoring():
    """Background task for AI monitoring and alerts"""
    while True:
        try:
            # Check if models need retraining
            if ai_service.last_training_time:
                time_since_training = datetime.now() - ai_service.last_training_time
                if time_since_training.total_seconds() > settings.ai_retrain_interval:
                    logger.info("Retraining AI models...")
                    await ai_service.train_models()
            
            # AI-based monitoring and alerts
            with db_service.get_session_context() as db:
                running_trains = db.query(Train).filter(Train.status == "Running").all()
                
                for train in running_trains:
                    # Predict potential delays
                    features = {
                        "hour": datetime.now().hour,
                        "day_of_week": datetime.now().weekday(),
                        "train_type": {"Express": 0, "Local": 1, "Freight": 2, "Special": 3}.get(train.train_type, 0),
                        "priority": train.priority,
                        "speed": train.speed,
                        "traffic_density": 0.6,  # Could be calculated from actual data
                        "track_congestion": 0.4
                    }
                    
                    prediction = ai_service.predict_delay(features)
                    
                    if prediction.get("risk_level") in ["High", "Critical"]:
                        alert_data = {
                            "type": "ai_alert",
                            "timestamp": datetime.now().isoformat(),
                            "train_id": train.train_id,
                            "alert": f"High delay risk detected for {train.train_id}",
                            "prediction": prediction
                        }
                        
                        await manager.broadcast(json.dumps(alert_data))
                        
        except Exception as e:
            logger.error(f"Error in AI monitoring: {e}")
        
        await asyncio.sleep(60)  # Check every minute

def create_app():
    """Factory function to create the app"""
    return app

if __name__ == "__main__":
    uvicorn.run(
        "app:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level=settings.log_level.lower()
    )