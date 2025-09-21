from pydantic_settings import BaseSettings
from typing import Optional
import os

class Settings(BaseSettings):
    # Application
    app_name: str = "AI Railway Traffic Control System"
    app_version: str = "2.0.0"
    debug: bool = True
    
    # Server
    host: str = "127.0.0.1"
    port: int = 8000
    
    # Database
    database_url: str = "sqlite:///./railway_control.db"
    database_echo: bool = False
    
    # Security
    secret_key: str = "your-secret-key-change-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    
    # CORS
    cors_origins: list = ["http://localhost:8000", "http://127.0.0.1:8000", "http://localhost:3000", "http://127.0.0.1:3000", "*"]
    
    # AI/ML
    ai_model_path: str = "./models"
    ai_retrain_interval: int = 3600  # seconds
    
    # WebSocket
    websocket_ping_interval: int = 10
    websocket_ping_timeout: int = 5
    
    # Background Tasks
    redis_url: str = "redis://localhost:6379"
    
    # Logging
    log_level: str = "INFO"
    log_file: str = "./logs/railway_control.log"
    
    # Performance
    max_trains_per_track: int = 10
    update_interval: int = 1  # seconds
    
    # Safety
    min_distance_between_trains: float = 3.0  # km
    collision_warning_distance: float = 5.0  # km
    
    class Config:
        env_file = ".env"

# Global settings instance
settings = Settings()