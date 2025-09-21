from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, Enum
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional
import enum

# Import shared Base
from .base import Base

class TrainType(str, enum.Enum):
    EXPRESS = "Express"
    LOCAL = "Local"
    FREIGHT = "Freight"
    SPECIAL = "Special"

class TrainStatus(str, enum.Enum):
    RUNNING = "Running"
    DELAYED = "Delayed"
    STOPPED = "Stopped"
    COMPLETED = "Completed"
    MAINTENANCE = "Maintenance"

class Direction(str, enum.Enum):
    UP = "UP"
    DOWN = "DOWN"

# SQLAlchemy Model
class Train(Base):
    __tablename__ = "trains"
    
    id = Column(Integer, primary_key=True, index=True)
    train_id = Column(String(50), unique=True, index=True, nullable=False)
    train_type = Column(Enum(TrainType), nullable=False)
    priority = Column(Integer, nullable=False)
    speed = Column(Float, nullable=False)
    current_position = Column(Float, nullable=False)
    destination = Column(Float, nullable=False)
    scheduled_time = Column(DateTime, nullable=False)
    actual_time = Column(DateTime, nullable=True)
    status = Column(Enum(TrainStatus), default=TrainStatus.RUNNING)
    delay = Column(Float, default=0.0)
    track_id = Column(String(50), nullable=False)
    direction = Column(Enum(Direction), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Additional fields for enhanced functionality
    crew_size = Column(Integer, default=2)
    passenger_count = Column(Integer, default=0)
    cargo_weight = Column(Float, default=0.0)  # tons
    fuel_level = Column(Float, default=100.0)  # percentage
    last_maintenance = Column(DateTime, nullable=True)
    next_maintenance = Column(DateTime, nullable=True)
    is_emergency = Column(Boolean, default=False)

# Pydantic Models for API
class TrainBase(BaseModel):
    train_id: str = Field(..., min_length=3, max_length=20)
    train_type: TrainType
    priority: int = Field(..., ge=1, le=5)
    speed: float = Field(..., ge=0, le=300)
    current_position: float = Field(..., ge=0)
    destination: float = Field(..., ge=0)
    scheduled_time: datetime
    track_id: str
    direction: Direction
    crew_size: int = Field(default=2, ge=1, le=10)
    passenger_count: int = Field(default=0, ge=0)
    cargo_weight: float = Field(default=0.0, ge=0)
    fuel_level: float = Field(default=100.0, ge=0, le=100)

class TrainCreate(TrainBase):
    pass

class TrainUpdate(BaseModel):
    speed: Optional[float] = Field(None, ge=0, le=300)
    current_position: Optional[float] = Field(None, ge=0)
    status: Optional[TrainStatus] = None
    delay: Optional[float] = Field(None, ge=0)
    fuel_level: Optional[float] = Field(None, ge=0, le=100)
    passenger_count: Optional[int] = Field(None, ge=0)
    is_emergency: Optional[bool] = None

class TrainResponse(TrainBase):
    id: int
    status: TrainStatus
    delay: float
    created_at: datetime
    updated_at: datetime
    actual_time: Optional[datetime]
    last_maintenance: Optional[datetime]
    next_maintenance: Optional[datetime]
    is_emergency: bool
    
    class Config:
        from_attributes = True

class TrainMovementLog(BaseModel):
    train_id: str
    timestamp: datetime
    position: float
    speed: float
    status: TrainStatus
    track_id: str
    
class TrainMetrics(BaseModel):
    train_id: str
    average_speed: float
    total_distance: float
    on_time_percentage: float
    delay_minutes: float
    fuel_efficiency: float
    maintenance_score: float