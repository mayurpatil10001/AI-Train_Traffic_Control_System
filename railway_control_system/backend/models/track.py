from sqlalchemy import Column, Integer, String, Float, Boolean, Enum, DateTime
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List
import enum

# Import shared Base
from .base import Base

class TrackType(str, enum.Enum):
    MAIN = "Main"
    LOOP = "Loop"
    SIDING = "Siding"
    YARD = "Yard"

class TrackStatus(str, enum.Enum):
    OPERATIONAL = "Operational"
    MAINTENANCE = "Maintenance"
    CLOSED = "Closed"
    EMERGENCY = "Emergency"

# SQLAlchemy Model
class Track(Base):
    __tablename__ = "tracks"
    
    id = Column(Integer, primary_key=True, index=True)
    track_id = Column(String(50), unique=True, index=True, nullable=False)
    track_name = Column(String(100), nullable=False)
    length = Column(Float, nullable=False)  # km
    track_type = Column(Enum(TrackType), nullable=False)
    capacity = Column(Integer, nullable=False)
    y_position = Column(Float, nullable=False)  # For visualization
    status = Column(Enum(TrackStatus), default=TrackStatus.OPERATIONAL)
    
    # Enhanced fields
    max_speed = Column(Float, default=120.0)  # km/h
    gradient = Column(Float, default=0.0)  # percentage
    electrified = Column(Boolean, default=True)
    double_track = Column(Boolean, default=False)
    last_inspection = Column(DateTime, nullable=True)
    next_inspection = Column(DateTime, nullable=True)
    maintenance_score = Column(Float, default=100.0)  # 0-100
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

# Pydantic Models
class TrackBase(BaseModel):
    track_id: str = Field(..., min_length=3, max_length=20)
    track_name: str = Field(..., min_length=3, max_length=50)
    length: float = Field(..., gt=0, le=1000)
    track_type: TrackType
    capacity: int = Field(..., ge=1, le=20)
    y_position: float = Field(..., ge=-3, le=3)
    max_speed: float = Field(default=120.0, gt=0, le=300)
    gradient: float = Field(default=0.0, ge=-10, le=10)
    electrified: bool = Field(default=True)
    double_track: bool = Field(default=False)

class TrackCreate(TrackBase):
    pass

class TrackUpdate(BaseModel):
    track_name: Optional[str] = Field(None, min_length=3, max_length=50)
    status: Optional[TrackStatus] = None
    capacity: Optional[int] = Field(None, ge=1, le=20)
    max_speed: Optional[float] = Field(None, gt=0, le=300)
    maintenance_score: Optional[float] = Field(None, ge=0, le=100)
    electrified: Optional[bool] = None
    double_track: Optional[bool] = None

class TrackResponse(TrackBase):
    id: int
    status: TrackStatus
    last_inspection: Optional[datetime]
    next_inspection: Optional[datetime]
    maintenance_score: float
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

class TrackUtilization(BaseModel):
    track_id: str
    track_name: str
    current_trains: int
    capacity: int
    utilization_percentage: float
    status: TrackStatus
    avg_speed: float
    congestion_level: str  # Low, Medium, High, Critical

class TrackMetrics(BaseModel):
    track_id: str
    total_trains_today: int
    average_utilization: float
    peak_utilization: float
    incident_count: int
    on_time_performance: float
    maintenance_alerts: int