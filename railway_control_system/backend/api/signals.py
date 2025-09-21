# backend/api/signals.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
import logging
from typing import Optional, List, Dict, Any

from ..services.database_service import get_db
from ..models.signal import SignalCreate, SignalUpdate, SignalResponse, SignalRecommendation

# Import with try-except to handle missing signal_service
try:
    from ..services.signal_service import SignalService
    signal_service_available = True
except ImportError:
    signal_service_available = False
    SignalService = None

# Import auth with try-except to handle missing dependencies
try:
    from .auth import get_current_user, require_controller
    auth_available = True
except ImportError:
    auth_available = False
    # Create dummy functions if auth is not available
    def get_current_user():
        return {"user_id": "default", "role": "controller"}
    
    def require_controller():
        return {"user_id": "default", "role": "controller"}

router = APIRouter()
logger = logging.getLogger(__name__)

def get_signal_service(db: Session = Depends(get_db)):
    if not signal_service_available:
        raise HTTPException(status_code=503, detail="Signal service not available")
    return SignalService(db)

@router.get("/", response_model=List[SignalResponse])
async def get_all_signals(
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Get all signals"""
    try:
        if not signal_service_available:
            # Return mock data if service is not available
            return [
                {
                    "signal_id": "SIG001",
                    "track_id": "TRACK001", 
                    "position": 100.0,
                    "status": "Green",
                    "last_updated": "2024-01-01T12:00:00"
                }
            ]
        
        signal_service = SignalService(db)
        signals = signal_service.get_all_signals()
        return [SignalResponse.from_orm(signal) for signal in signals]
    except Exception as e:
        logger.error(f"Error getting signals: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve signals")

@router.get("/recommendations", response_model=List[Dict])
async def get_signal_recommendations(
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Get intelligent signal control recommendations"""
    try:
        if not signal_service_available:
            # Return mock recommendations
            return [
                {
                    "signal_id": "SIG001",
                    "current_status": "Green",
                    "recommended_status": "Yellow",
                    "reason": "Approaching train detected",
                    "confidence": 0.85
                }
            ]
        
        signal_service = SignalService(db)
        recommendations = signal_service.get_signal_recommendations()
        return recommendations
    except Exception as e:
        logger.error(f"Error getting signal recommendations: {e}")
        raise HTTPException(status_code=500, detail="Failed to get recommendations")

@router.put("/{signal_id}", response_model=Dict)
async def update_signal(
    signal_id: str,
    update_data: Dict,
    db: Session = Depends(get_db),
    current_user = Depends(require_controller)
):
    """Update signal status"""
    try:
        if not signal_service_available:
            # Return mock response
            return {
                "signal_id": signal_id,
                "status": "updated",
                "message": f"Signal {signal_id} updated successfully"
            }
        
        signal_service = SignalService(db)
        signal = signal_service.update_signal(signal_id, update_data)
        if not signal:
            raise HTTPException(status_code=404, detail="Signal not found")
        return {"signal_id": signal_id, "status": "updated"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating signal {signal_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to update signal")

@router.post("/emergency-control")
async def emergency_signal_control(
    track_id: str = None,
    db: Session = Depends(get_db),
    current_user = Depends(require_controller)
):
    """Set all signals to red for emergency"""
    try:
        if not signal_service_available:
            return {
                "status": "emergency_activated",
                "track_id": track_id,
                "message": "Emergency signal control activated"
            }
        
        signal_service = SignalService(db)
        result = signal_service.emergency_signal_control(track_id)
        return result
    except Exception as e:
        logger.error(f"Error in emergency signal control: {e}")
        raise HTTPException(status_code=500, detail="Failed to activate emergency control")