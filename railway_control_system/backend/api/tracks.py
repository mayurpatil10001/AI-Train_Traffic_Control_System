from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
import logging

from ..services.database_service import get_db
from ..models.track import Track, TrackCreate, TrackUpdate, TrackResponse, TrackUtilization
from ..models.train import Train
from .auth import get_current_user, require_controller

router = APIRouter()
logger = logging.getLogger(__name__)

@router.get("/", response_model=List[TrackResponse])
async def get_all_tracks(
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Get all tracks"""
    try:
        tracks = db.query(Track).all()
        return [TrackResponse.from_orm(track) for track in tracks]
    except Exception as e:
        logger.error(f"Error getting tracks: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve tracks"
        )

@router.get("/utilization", response_model=List[TrackUtilization])
async def get_track_utilization(
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Get utilization metrics for all tracks"""
    try:
        tracks = db.query(Track).all()
        utilization_data = []
        
        for track in tracks:
            # Get current trains on track
            current_trains = db.query(Train).filter(
                Train.track_id == track.track_id,
                Train.status == "Running"
            ).count()
            
            utilization_percentage = (current_trains / track.capacity) * 100
            
            # Calculate average speed
            running_trains = db.query(Train).filter(
                Train.track_id == track.track_id,
                Train.status == "Running"
            ).all()
            
            avg_speed = sum(t.speed for t in running_trains) / len(running_trains) if running_trains else 0
            
            # Determine congestion level
            if utilization_percentage > 80:
                congestion_level = "Critical"
            elif utilization_percentage > 60:
                congestion_level = "High"
            elif utilization_percentage > 40:
                congestion_level = "Medium"
            else:
                congestion_level = "Low"
            
            utilization_data.append(TrackUtilization(
                track_id=track.track_id,
                track_name=track.track_name,
                current_trains=current_trains,
                capacity=track.capacity,
                utilization_percentage=utilization_percentage,
                status=track.status,
                avg_speed=avg_speed,
                congestion_level=congestion_level
            ))
        
        return utilization_data
    except Exception as e:
        logger.error(f"Error getting track utilization: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve track utilization"
        )

@router.get("/{track_id}", response_model=TrackResponse)
async def get_track(
    track_id: str,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Get specific track by ID"""
    try:
        track = db.query(Track).filter(Track.track_id == track_id).first()
        if not track:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Track not found"
            )
        return TrackResponse.from_orm(track)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting track {track_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve track"
        )

@router.post("/", response_model=TrackResponse)
async def create_track(
    track_data: TrackCreate,
    db: Session = Depends(get_db),
    current_user = Depends(require_controller)
):
    """Create new track"""
    try:
        # Check if track ID already exists
        existing = db.query(Track).filter(Track.track_id == track_data.track_id).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Track ID already exists"
            )
        
        track = Track(**track_data.dict())
        db.add(track)
        db.commit()
        db.refresh(track)
        
        return TrackResponse.from_orm(track)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating track: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create track"
        )

@router.put("/{track_id}", response_model=TrackResponse)
async def update_track(
    track_id: str,
    update_data: TrackUpdate,
    db: Session = Depends(get_db),
    current_user = Depends(require_controller)
):
    """Update track information"""
    try:
        track = db.query(Track).filter(Track.track_id == track_id).first()
        if not track:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Track not found"
            )
        
        update_dict = update_data.dict(exclude_unset=True)
        for field, value in update_dict.items():
            setattr(track, field, value)
        
        db.commit()
        db.refresh(track)
        
        return TrackResponse.from_orm(track)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating track {track_id}: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update track"
        )

@router.get("/{track_id}/trains")
async def get_trains_on_track(
    track_id: str,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Get all trains currently on specific track"""
    try:
        # Verify track exists
        track = db.query(Track).filter(Track.track_id == track_id).first()
        if not track:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Track not found"
            )
        
        trains = db.query(Train).filter(Train.track_id == track_id).all()
        
        return {
            "track_id": track_id,
            "track_name": track.track_name,
            "total_trains": len(trains),
            "running_trains": len([t for t in trains if t.status == "Running"]),
            "trains": [
                {
                    "train_id": train.train_id,
                    "train_type": train.train_type,
                    "status": train.status,
                    "current_position": train.current_position,
                    "speed": train.speed,
                    "delay": train.delay,
                    "direction": train.direction
                }
                for train in trains
            ]
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting trains on track {track_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve trains on track"
        )