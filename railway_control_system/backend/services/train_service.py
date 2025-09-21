from sqlalchemy.orm import Session
from typing import List, Optional, Dict
from datetime import datetime, timedelta
import logging
import numpy as np
from ..models.train import Train, TrainCreate, TrainUpdate, TrainStatus, Direction
from ..models.track import Track
from ..config.settings import settings

logger = logging.getLogger(__name__)

class TrainService:
    def __init__(self, db_session: Session):
        self.db = db_session
        
    def get_all_trains(self) -> List[Train]:
        """Get all trains from database"""
        return self.db.query(Train).all()
    
    def get_train_by_id(self, train_id: str) -> Optional[Train]:
        """Get train by ID"""
        return self.db.query(Train).filter(Train.train_id == train_id).first()
    
    def get_trains_by_status(self, status: TrainStatus) -> List[Train]:
        """Get trains by status"""
        return self.db.query(Train).filter(Train.status == status).all()
    
    def get_trains_by_track(self, track_id: str) -> List[Train]:
        """Get trains on specific track"""
        return self.db.query(Train).filter(Train.track_id == track_id).all()
    
    def create_train(self, train_data: TrainCreate) -> Train:
        """Create new train"""
        # Check if train ID already exists
        existing = self.get_train_by_id(train_data.train_id)
        if existing:
            raise ValueError(f"Train {train_data.train_id} already exists")
        
        # Check track capacity
        track_trains = self.get_trains_by_track(train_data.track_id)
        running_trains = [t for t in track_trains if t.status == TrainStatus.RUNNING]
        
        track = self.db.query(Track).filter(Track.track_id == train_data.track_id).first()
        if track and len(running_trains) >= track.capacity:
            raise ValueError(f"Track {train_data.track_id} is at capacity")
        
        train = Train(**train_data.dict())
        self.db.add(train)
        self.db.commit()
        self.db.refresh(train)
        
        logger.info(f"Created train {train.train_id}")
        return train
    
    def update_train(self, train_id: str, update_data: TrainUpdate) -> Optional[Train]:
        """Update train information"""
        train = self.get_train_by_id(train_id)
        if not train:
            return None
        
        update_dict = update_data.dict(exclude_unset=True)
        for field, value in update_dict.items():
            setattr(train, field, value)
        
        train.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(train)
        
        logger.info(f"Updated train {train_id}")
        return train
    
    def delete_train(self, train_id: str) -> bool:
        """Delete train"""
        train = self.get_train_by_id(train_id)
        if not train:
            return False
        
        self.db.delete(train)
        self.db.commit()
        
        logger.info(f"Deleted train {train_id}")
        return True
    
    def update_train_position(self, train_id: str, new_position: float) -> Optional[Train]:
        """Update train position with collision detection"""
        train = self.get_train_by_id(train_id)
        if not train:
            return None
        
        # Check for potential collisions
        collisions = self.check_collisions_for_train(train, new_position)
        if collisions:
            logger.warning(f"Collision detected for train {train_id}: {collisions}")
            # Could implement emergency stop or alert here
        
        train.current_position = new_position
        train.updated_at = datetime.utcnow()
        
        # Check if train reached destination
        if train.direction == Direction.UP and new_position >= train.destination:
            train.status = TrainStatus.COMPLETED
            train.current_position = train.destination
            train.actual_time = datetime.utcnow()
        elif train.direction == Direction.DOWN and new_position <= train.destination:
            train.status = TrainStatus.COMPLETED
            train.current_position = train.destination
            train.actual_time = datetime.utcnow()
        
        self.db.commit()
        return train
    
    def check_collisions_for_train(self, train: Train, new_position: float) -> List[Dict]:
        """Check for potential collisions with other trains"""
        collisions = []
        same_track_trains = self.get_trains_by_track(train.track_id)
        
        for other_train in same_track_trains:
            if other_train.id == train.id or other_train.status != TrainStatus.RUNNING:
                continue
            
            distance = abs(new_position - other_train.current_position)
            
            # Different safety distances based on direction
            if train.direction == other_train.direction:
                min_distance = settings.min_distance_between_trains
            else:
                min_distance = settings.collision_warning_distance
            
            if distance < min_distance:
                collisions.append({
                    'other_train': other_train.train_id,
                    'distance': distance,
                    'min_distance': min_distance,
                    'severity': 'CRITICAL' if distance < min_distance * 0.5 else 'HIGH'
                })
        
        return collisions
    
    def get_train_metrics(self, train_id: str) -> Optional[Dict]:
        """Get performance metrics for a specific train"""
        train = self.get_train_by_id(train_id)
        if not train:
            return None
        
        # Calculate metrics
        total_distance = abs(train.destination - train.current_position)
        if train.status == TrainStatus.COMPLETED:
            total_distance = abs(train.destination - 0)  # Assuming start at 0
        
        # Calculate efficiency metrics
        scheduled_duration = (train.scheduled_time - datetime.utcnow()).total_seconds() / 3600
        if train.actual_time:
            actual_duration = (train.actual_time - train.created_at).total_seconds() / 3600
            on_time_performance = max(0, 100 - (train.delay / max(scheduled_duration * 60, 1)) * 100)
        else:
            actual_duration = 0
            on_time_performance = 100 - min(train.delay * 5, 100)  # Rough estimate
        
        fuel_efficiency = 100 - (100 - train.fuel_level) * (total_distance / 100)  # Simplified
        
        return {
            'train_id': train_id,
            'total_distance': total_distance,
            'average_speed': train.speed,
            'on_time_performance': round(on_time_performance, 1),
            'delay_minutes': train.delay,
            'fuel_efficiency': round(max(0, fuel_efficiency), 1),
            'maintenance_score': 100,  # Would be calculated from maintenance data
            'status': train.status,
            'utilization': round((total_distance / 100) * 100, 1)  # Simplified metric
        }
    
    def simulate_train_movement(self) -> Dict:
        """Simulate realistic train movement for all running trains"""
        running_trains = self.get_trains_by_status(TrainStatus.RUNNING)
        updates = []
        
        for train in running_trains:
            # Calculate new position based on speed and time
            time_delta = (datetime.utcnow() - train.updated_at).total_seconds() / 3600  # hours
            speed_variation = np.random.normal(1.0, 0.05)  # 5% speed variation
            actual_speed = train.speed * speed_variation
            
            if train.direction == Direction.UP:
                new_position = train.current_position + (actual_speed * time_delta)
            else:
                new_position = train.current_position - (actual_speed * time_delta)
            
            # Update position with collision checking
            updated_train = self.update_train_position(train.train_id, new_position)
            if updated_train:
                updates.append({
                    'train_id': train.train_id,
                    'old_position': train.current_position,
                    'new_position': updated_train.current_position,
                    'status': updated_train.status
                })
        
        return {
            'timestamp': datetime.utcnow().isoformat(),
            'updates': updates,
            'total_updated': len(updates)
        }
    
    def get_track_congestion(self, track_id: str) -> Dict:
        """Calculate congestion metrics for a track"""
        track_trains = self.get_trains_by_track(track_id)
        running_trains = [t for t in track_trains if t.status == TrainStatus.RUNNING]
        
        track = self.db.query(Track).filter(Track.track_id == track_id).first()
        if not track:
            return {'error': 'Track not found'}
        
        utilization = len(running_trains) / track.capacity
        
        # Calculate average speed
        if running_trains:
            avg_speed = sum(t.speed for t in running_trains) / len(running_trains)
            avg_delay = sum(t.delay for t in running_trains) / len(running_trains)
        else:
            avg_speed = 0
            avg_delay = 0
        
        # Determine congestion level
        if utilization > 0.8:
            congestion_level = 'Critical'
        elif utilization > 0.6:
            congestion_level = 'High'
        elif utilization > 0.4:
            congestion_level = 'Medium'
        else:
            congestion_level = 'Low'
        
        return {
            'track_id': track_id,
            'current_trains': len(running_trains),
            'capacity': track.capacity,
            'utilization_percentage': round(utilization * 100, 1),
            'congestion_level': congestion_level,
            'avg_speed': round(avg_speed, 1),
            'avg_delay': round(avg_delay, 1),
            'efficiency_score': round(max(0, 100 - (utilization * 50) - (avg_delay * 2)), 1)
        }
    
    def emergency_stop_all(self, reason: str = "Emergency") -> Dict:
        """Emergency stop all running trains"""
        running_trains = self.get_trains_by_status(TrainStatus.RUNNING)
        stopped_count = 0
        
        for train in running_trains:
            train.status = TrainStatus.STOPPED
            train.updated_at = datetime.utcnow()
            stopped_count += 1
        
        self.db.commit()
        
        logger.critical(f"Emergency stop activated: {stopped_count} trains stopped. Reason: {reason}")
        
        return {
            'timestamp': datetime.utcnow().isoformat(),
            'reason': reason,
            'trains_stopped': stopped_count,
            'status': 'Emergency stop activated'
        }
    
    def resume_operations(self) -> Dict:
        """Resume normal operations for stopped trains"""
        stopped_trains = self.get_trains_by_status(TrainStatus.STOPPED)
        resumed_count = 0
        
        for train in stopped_trains:
            # Only resume if not due to mechanical issues
            if not train.is_emergency:
                train.status = TrainStatus.RUNNING
                train.updated_at = datetime.utcnow()
                resumed_count += 1
        
        self.db.commit()
        
        logger.info(f"Operations resumed: {resumed_count} trains running")
        
        return {
            'timestamp': datetime.utcnow().isoformat(),
            'trains_resumed': resumed_count,
            'status': 'Operations resumed'
        }