from sqlalchemy import Column, Integer, String, Float, DateTime, Enum, Boolean
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional
import enum

# Import shared Base
from .base import Base

class SignalStatus(str, enum.Enum):
    GREEN = "GREEN"
    YELLOW = "YELLOW"
    RED = "RED"
    FAULT = "FAULT"

class SignalType(str, enum.Enum):
    AUTOMATIC = "Automatic"
    MANUAL = "Manual"
    CONTROLLED = "Controlled"

# SQLAlchemy Model
class Signal(Base):
    __tablename__ = "signals"
    
    id = Column(Integer, primary_key=True, index=True)
    signal_id = Column(String(50), unique=True, index=True, nullable=False)
    track_id = Column(String(50), nullable=False)
    position = Column(Float, nullable=False)  # km from start
    status = Column(Enum(SignalStatus), default=SignalStatus.GREEN)
    signal_type = Column(Enum(SignalType), default=SignalType.AUTOMATIC)
    
    # Additional fields
    is_operational = Column(Boolean, default=True)
    last_maintenance = Column(DateTime, nullable=True)
    next_maintenance = Column(DateTime, nullable=True)
    fault_count = Column(Integer, default=0)
    manual_override = Column(Boolean, default=False)
    override_reason = Column(String(200), nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

# Pydantic Models
class SignalBase(BaseModel):
    signal_id: str = Field(..., min_length=3, max_length=20)
    track_id: str = Field(..., min_length=3, max_length=20)
    position: float = Field(..., ge=0, le=1000)
    signal_type: SignalType = SignalType.AUTOMATIC

class SignalCreate(SignalBase):
    pass

class SignalUpdate(BaseModel):
    status: Optional[SignalStatus] = None
    is_operational: Optional[bool] = None
    manual_override: Optional[bool] = None
    override_reason: Optional[str] = Field(None, max_length=200)

class SignalResponse(SignalBase):
    id: int
    status: SignalStatus
    is_operational: bool
    fault_count: int
    manual_override: bool
    override_reason: Optional[str]
    last_maintenance: Optional[datetime]
    next_maintenance: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

class SignalRecommendation(BaseModel):
    signal_id: str
    current_status: SignalStatus
    recommended_status: SignalStatus
    reason: str
    confidence: float = Field(..., ge=0, le=1)
    priority: str  # LOW, MEDIUM, HIGH, CRITICAL

class SignalControlRequest(BaseModel):
    signal_ids: list[str]
    target_status: SignalStatus
    reason: str
    override_safety: bool = False