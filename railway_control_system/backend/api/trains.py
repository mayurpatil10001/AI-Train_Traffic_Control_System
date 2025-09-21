from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
import logging

from ..services.database_service import get_db
from ..services.train_service import TrainService
from ..models.train import TrainCreate, TrainUpdate, TrainResponse, TrainStatus
from .auth import get_current_user, require_controller

router = APIRouter()
logger = logging.getLogger(__name__)

def get_train_service(db: Session = Depends(get_db)) -> TrainService:
    """Dependency to get TrainService instance"""
    return TrainService(db)

@router.get("/", response_model=List[TrainResponse])
async def get_all_trains(
    status: Optional[TrainStatus] = None,
    track_id: Optional[str] = None,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    train_service: TrainService = Depends(get_train_service),
    current_user = Depends(get_current_user)
):
    """Get all trains with optional filtering"""
    try:
        if status:
            trains = train_service.get_trains_by_status(status)
        elif track_id:
            trains = train_service.get_trains_by_track(track_id)
        else:
            trains = train_service.get_all_trains()
        
        # Apply pagination
        trains = trains[offset:offset + limit]
        
        return [TrainResponse.from_orm(train) for train in trains]
    except Exception as e:
        logger.error(f"Error getting trains: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve trains"
        )

@router.get("/{train_id}", response_model=TrainResponse)
async def get_train(
    train_id: str,
    train_service: TrainService = Depends(get_train_service),
    current_user = Depends(get_current_user)
):
    """Get specific train by ID"""
    try:
        train = train_service.get_train_by_id(train_id)
        if not train:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Train not found"
            )
        return TrainResponse.from_orm(train)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting train {train_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve train"
        )

@router.post("/", response_model=TrainResponse)
async def create_train(
    train_data: TrainCreate,
    train_service: TrainService = Depends(get_train_service),
    current_user = Depends(require_controller)
):
    """Create new train"""
    try:
        train = train_service.create_train(train_data)
        return TrainResponse.from_orm(train)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error creating train: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create train"
        )

@router.put("/{train_id}", response_model=TrainResponse)
async def update_train(
    train_id: str,
    update_data: TrainUpdate,
    train_service: TrainService = Depends(get_train_service),
    current_user = Depends(require_controller)
):
    """Update train information"""
    try:
        train = train_service.update_train(train_id, update_data)
        if not train:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Train not found"
            )
        return TrainResponse.from_orm(train)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating train {train_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update train"
        )

@router.delete("/{train_id}")
async def delete_train(
    train_id: str,
    train_service: TrainService = Depends(get_train_service),
    current_user = Depends(require_controller)
):
    """Delete train"""
    try:
        success = train_service.delete_train(train_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Train not found"
            )
        return {"message": "Train deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting train {train_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete train"
        )

@router.post("/{train_id}/position")
async def update_train_position(
    train_id: str,
    new_position: float,
    train_service: TrainService = Depends(get_train_service),
    current_user = Depends(require_controller)
):
    """Update train position"""
    try:
        train = train_service.update_train_position(train_id, new_position)
        if not train:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Train not found"
            )
        return {
            "train_id": train_id,
            "new_position": train.current_position,
            "status": train.status,
            "message": "Position updated successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating train position {train_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update train position"
        )

@router.get("/{train_id}/metrics")
async def get_train_metrics(
    train_id: str,
    train_service: TrainService = Depends(get_train_service),
    current_user = Depends(get_current_user)
):
    """Get performance metrics for specific train"""
    try:
        metrics = train_service.get_train_metrics(train_id)
        if not metrics:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Train not found"
            )
        return metrics
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting train metrics {train_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve train metrics"
        )

@router.post("/simulate-movement")
async def simulate_train_movement(
    train_service: TrainService = Depends(get_train_service),
    current_user = Depends(require_controller)
):
    """Simulate realistic train movement for all running trains"""
    try:
        result = train_service.simulate_train_movement()
        return result
    except Exception as e:
        logger.error(f"Error simulating train movement: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to simulate train movement"
        )

@router.post("/emergency-stop")
async def emergency_stop_all_trains(
    reason: str = "Manual emergency stop",
    train_service: TrainService = Depends(get_train_service),
    current_user = Depends(require_controller)
):
    """Emergency stop all running trains"""
    try:
        result = train_service.emergency_stop_all(reason)
        logger.critical(f"Emergency stop activated by {current_user.username}: {reason}")
        return result
    except Exception as e:
        logger.error(f"Error activating emergency stop: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to activate emergency stop"
        )

@router.post("/resume-operations")
async def resume_train_operations(
    train_service: TrainService = Depends(get_train_service),
    current_user = Depends(require_controller)
):
    """Resume normal train operations"""
    try:
        result = train_service.resume_operations()
        logger.info(f"Operations resumed by {current_user.username}")
        return result
    except Exception as e:
        logger.error(f"Error resuming operations: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to resume operations"
        )

@router.get("/track/{track_id}/congestion")
async def get_track_congestion(
    track_id: str,
    train_service: TrainService = Depends(get_train_service),
    current_user = Depends(get_current_user)
):
    """Get congestion metrics for specific track"""
    try:
        congestion = train_service.get_track_congestion(track_id)
        return congestion
    except Exception as e:
        logger.error(f"Error getting track congestion {track_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve track congestion data"
        )