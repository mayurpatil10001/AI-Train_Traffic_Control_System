from sqlalchemy.orm import Session
from typing import List, Optional, Dict
from datetime import datetime, timedelta
import logging
from ..models.signal import Signal, SignalCreate, SignalUpdate, SignalStatus, SignalRecommendation
from ..models.train import Train, TrainStatus
from ..models.track import Track
from ..config.settings import settings

logger = logging.getLogger(__name__)

class SignalService:
    def __init__(self, db_session: Session):
        self.db = db_session
        
    def get_all_signals(self) -> List[Signal]:
        """Get all signals from database"""
        return self.db.query(Signal).all()
    
    def get_signal_by_id(self, signal_id: str) -> Optional[Signal]:
        """Get signal by ID"""
        return self.db.query(Signal).filter(Signal.signal_id == signal_id).first()
    
    def get_signals_by_track(self, track_id: str) -> List[Signal]:
        """Get all signals on a specific track"""
        return self.db.query(Signal).filter(Signal.track_id == track_id).all()
    
    def get_signals_by_status(self, status: SignalStatus) -> List[Signal]:
        """Get signals by status"""
        return self.db.query(Signal).filter(Signal.status == status).all()
    
    def create_signal(self, signal_data: SignalCreate) -> Signal:
        """Create new signal"""
        # Check if signal ID already exists
        existing = self.get_signal_by_id(signal_data.signal_id)
        if existing:
            raise ValueError(f"Signal {signal_data.signal_id} already exists")
        
        # Verify track exists
        track = self.db.query(Track).filter(Track.track_id == signal_data.track_id).first()
        if not track:
            raise ValueError(f"Track {signal_data.track_id} does not exist")
        
        # Check position is within track bounds
        if signal_data.position > track.length:
            raise ValueError(f"Signal position {signal_data.position} exceeds track length {track.length}")
        
        signal = Signal(**signal_data.dict())
        self.db.add(signal)
        self.db.commit()
        self.db.refresh(signal)
        
        logger.info(f"Created signal {signal.signal_id} on track {signal.track_id}")
        return signal
    
    def update_signal(self, signal_id: str, update_data: SignalUpdate) -> Optional[Signal]:
        """Update signal information"""
        signal = self.get_signal_by_id(signal_id)
        if not signal:
            return None
        
        update_dict = update_data.dict(exclude_unset=True)
        
        # Handle status changes
        if 'status' in update_dict:
            old_status = signal.status
            new_status = update_dict['status']
            
            # Log status change
            logger.info(f"Signal {signal_id} status changed from {old_status} to {new_status}")
            
            # Check safety constraints
            if not self._is_status_change_safe(signal, new_status):
                logger.warning(f"Unsafe status change attempted for signal {signal_id}")
                if not update_data.dict().get('override_safety', False):
                    raise ValueError("Status change rejected for safety reasons")
        
        # Apply updates
        for field, value in update_dict.items():
            setattr(signal, field, value)
        
        signal.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(signal)
        
        return signal
    
    def delete_signal(self, signal_id: str) -> bool:
        """Delete signal"""
        signal = self.get_signal_by_id(signal_id)
        if not signal:
            return False
        
        self.db.delete(signal)
        self.db.commit()
        
        logger.info(f"Deleted signal {signal_id}")
        return True
    
    def get_signal_recommendations(self) -> List[SignalRecommendation]:
        """Generate intelligent signal control recommendations"""
        recommendations = []
        signals = self.get_all_signals()
        
        for signal in signals:
            if not signal.is_operational:
                continue
                
            recommendation = self._analyze_signal_requirements(signal)
            if recommendation:
                recommendations.append(recommendation)
        
        return recommendations
    
    def _analyze_signal_requirements(self, signal: Signal) -> Optional[SignalRecommendation]:
        """Analyze signal requirements based on train positions"""
        # Get trains on the same track
        trains_on_track = self.db.query(Train).filter(
            Train.track_id == signal.track_id,
            Train.status == TrainStatus.RUNNING
        ).all()
        
        if not trains_on_track:
            # No trains on track, signal can be green
            if signal.status != SignalStatus.GREEN:
                return SignalRecommendation(
                    signal_id=signal.signal_id,
                    current_status=signal.status,
                    recommended_status=SignalStatus.GREEN,
                    reason="No trains on track",
                    confidence=0.95,
                    priority="LOW"
                )
            return None
        
        # Check for trains near the signal
        nearby_trains = []
        for train in trains_on_track:
            distance = abs(train.current_position - signal.position)
            if distance <= 10:  # Within 10km
                nearby_trains.append((train, distance))
        
        if not nearby_trains:
            # No nearby trains, signal can be green
            if signal.status != SignalStatus.GREEN:
                return SignalRecommendation(
                    signal_id=signal.signal_id,
                    current_status=signal.status,
                    recommended_status=SignalStatus.GREEN,
                    reason="No trains within 10km",
                    confidence=0.9,
                    priority="MEDIUM"
                )
            return None
        
        # Sort by distance
        nearby_trains.sort(key=lambda x: x[1])
        closest_train, closest_distance = nearby_trains[0]
        
        # Determine recommended status based on closest train
        if closest_distance < 2:  # Very close
            recommended_status = SignalStatus.RED
            priority = "CRITICAL"
            confidence = 0.98
            reason = f"Train {closest_train.train_id} within {closest_distance:.1f}km"
        elif closest_distance < 5:  # Moderately close
            recommended_status = SignalStatus.YELLOW
            priority = "HIGH"
            confidence = 0.85
            reason = f"Train {closest_train.train_id} approaching at {closest_distance:.1f}km"
        else:  # Far but within range
            recommended_status = SignalStatus.GREEN
            priority = "MEDIUM"
            confidence = 0.75
            reason = f"Train {closest_train.train_id} at safe distance {closest_distance:.1f}km"
        
        # Check for multiple trains
        if len(nearby_trains) > 1:
            recommended_status = SignalStatus.RED
            priority = "CRITICAL"
            confidence = 0.95
            reason = f"Multiple trains detected: {len(nearby_trains)} trains within 10km"
        
        # Only recommend if current status is different
        if signal.status != recommended_status:
            return SignalRecommendation(
                signal_id=signal.signal_id,
                current_status=signal.status,
                recommended_status=recommended_status,
                reason=reason,
                confidence=confidence,
                priority=priority
            )
        
        return None
    
    def _is_status_change_safe(self, signal: Signal, new_status: SignalStatus) -> bool:
        """Check if status change is safe"""
        if new_status == SignalStatus.GREEN:
            # Check if there are trains very close to the signal
            trains_on_track = self.db.query(Train).filter(
                Train.track_id == signal.track_id,
                Train.status == TrainStatus.RUNNING
            ).all()
            
            for train in trains_on_track:
                distance = abs(train.current_position - signal.position)
                if distance < settings.min_distance_between_trains:
                    return False
        
        return True
    
    def batch_update_signals(self, updates: List[Dict]) -> Dict:
        """Update multiple signals at once"""
        successful_updates = []
        failed_updates = []
        
        for update in updates:
            try:
                signal_id = update.get('signal_id')
                update_data = SignalUpdate(**{k: v for k, v in update.items() if k != 'signal_id'})
                
                updated_signal = self.update_signal(signal_id, update_data)
                if updated_signal:
                    successful_updates.append(signal_id)
                else:
                    failed_updates.append({'signal_id': signal_id, 'reason': 'Signal not found'})
                    
            except Exception as e:
                failed_updates.append({'signal_id': signal_id, 'reason': str(e)})
        
        return {
            'successful': successful_updates,
            'failed': failed_updates,
            'total_processed': len(updates)
        }
    
    def get_track_signal_status(self, track_id: str) -> Dict:
        """Get comprehensive signal status for a track"""
        signals = self.get_signals_by_track(track_id)
        
        if not signals:
            return {'error': 'No signals found for track'}
        
        status_counts = {}
        operational_count = 0
        faulty_signals = []
        
        for signal in signals:
            status = signal.status.value
            status_counts[status] = status_counts.get(status, 0) + 1
            
            if signal.is_operational:
                operational_count += 1
            else:
                faulty_signals.append(signal.signal_id)
        
        total_signals = len(signals)
        operational_percentage = (operational_count / total_signals) * 100
        
        # Determine overall track signal health
        if operational_percentage == 100:
            health_status = "Excellent"
        elif operational_percentage >= 80:
            health_status = "Good"
        elif operational_percentage >= 60:
            health_status = "Fair"
        else:
            health_status = "Poor"
        
        return {
            'track_id': track_id,
            'total_signals': total_signals,
            'operational_signals': operational_count,
            'operational_percentage': round(operational_percentage, 1),
            'status_distribution': status_counts,
            'faulty_signals': faulty_signals,
            'health_status': health_status,
            'recommendations_available': len(self.get_signal_recommendations()) > 0
        }
    
    def simulate_automatic_control(self) -> Dict:
        """Simulate automatic signal control based on train positions"""
        recommendations = self.get_signal_recommendations()
        applied_changes = []
        errors = []
        
        for rec in recommendations:
            try:
                if rec.confidence >= 0.8:  # Only apply high-confidence recommendations
                    update_data = SignalUpdate(status=rec.recommended_status)
                    updated_signal = self.update_signal(rec.signal_id, update_data)
                    
                    if updated_signal:
                        applied_changes.append({
                            'signal_id': rec.signal_id,
                            'old_status': rec.current_status,
                            'new_status': rec.recommended_status,
                            'reason': rec.reason,
                            'confidence': rec.confidence
                        })
                        
            except Exception as e:
                errors.append({
                    'signal_id': rec.signal_id,
                    'error': str(e)
                })
        
        logger.info(f"Automatic control applied {len(applied_changes)} changes with {len(errors)} errors")
        
        return {
            'timestamp': datetime.utcnow().isoformat(),
            'changes_applied': applied_changes,
            'errors': errors,
            'total_recommendations': len(recommendations),
            'changes_count': len(applied_changes)
        }
    
    def emergency_signal_control(self, track_id: Optional[str] = None) -> Dict:
        """Set all signals to red for emergency situations"""
        if track_id:
            signals = self.get_signals_by_track(track_id)
            scope = f"track {track_id}"
        else:
            signals = self.get_all_signals()
            scope = "all tracks"
        
        emergency_count = 0
        for signal in signals:
            if signal.is_operational and signal.status != SignalStatus.RED:
                signal.status = SignalStatus.RED
                signal.manual_override = True
                signal.override_reason = "Emergency protocol activated"
                signal.updated_at = datetime.utcnow()
                emergency_count += 1
        
        self.db.commit()
        
        logger.critical(f"Emergency signal control activated for {scope}: {emergency_count} signals set to RED")
        
        return {
            'timestamp': datetime.utcnow().isoformat(),
            'scope': scope,
            'signals_affected': emergency_count,
            'status': 'Emergency signal control activated'
        }
    
    def reset_emergency_override(self, track_id: Optional[str] = None) -> Dict:
        """Reset emergency override and return to normal operation"""
        if track_id:
            signals = self.get_signals_by_track(track_id)
            scope = f"track {track_id}"
        else:
            signals = self.get_all_signals()
            scope = "all tracks"
        
        reset_count = 0
        for signal in signals:
            if signal.manual_override and signal.override_reason == "Emergency protocol activated":
                signal.manual_override = False
                signal.override_reason = None
                signal.updated_at = datetime.utcnow()
                reset_count += 1
        
        self.db.commit()
        
        logger.info(f"Emergency override reset for {scope}: {reset_count} signals returned to normal")
        
        return {
            'timestamp': datetime.utcnow().isoformat(),
            'scope': scope,
            'signals_reset': reset_count,
            'status': 'Emergency override cleared'
        }