# backend/api/analytics.py
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import logging
from fastapi import APIRouter

from ..services.database_service import get_db
from ..services.ai_service import ai_service
from ..models.train import Train, TrainStatus
from ..models.track import Track
from ..models.signal import Signal
from .auth import get_current_user

router = APIRouter()
analytics_router = APIRouter()
logger = logging.getLogger(__name__)

@analytics_router.get("/system-overview")
async def get_system_overview(
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Get comprehensive system overview"""
    try:
        # Train statistics
        total_trains = db.query(Train).count()
        running_trains = db.query(Train).filter(Train.status == TrainStatus.RUNNING).count()
        delayed_trains = db.query(Train).filter(Train.delay > 5).count()
        
        # Performance metrics
        avg_delay = db.query(func.avg(Train.delay)).scalar() or 0
        avg_speed = db.query(func.avg(Train.speed)).filter(Train.status == TrainStatus.RUNNING).scalar() or 0
        
        # Track utilization
        tracks = db.query(Track).all()
        track_utilization = {}
        for track in tracks:
            trains_on_track = db.query(Train).filter(
                Train.track_id == track.track_id,
                Train.status == TrainStatus.RUNNING
            ).count()
            track_utilization[track.track_id] = {
                "current_trains": trains_on_track,
                "capacity": track.capacity,
                "utilization_percentage": (trains_on_track / track.capacity) * 100
            }
        
        # Signal status
        signals = db.query(Signal).all()
        signal_status = {}
        for status_val in ["GREEN", "YELLOW", "RED", "FAULT"]:
            signal_status[status_val] = len([s for s in signals if s.status.value == status_val])
        
        return {
            "trains": {
                "total": total_trains,
                "running": running_trains,
                "delayed": delayed_trains,
                "on_time": total_trains - delayed_trains
            },
            "performance": {
                "average_delay": round(avg_delay, 2),
                "average_speed": round(avg_speed, 2),
                "on_time_percentage": round(((total_trains - delayed_trains) / total_trains) * 100, 1) if total_trains > 0 else 100
            },
            "track_utilization": track_utilization,
            "signals": signal_status,
            "ai_model": {
                "status": "active" if ai_service.is_trained else "training",
                "accuracy": round(ai_service.model_accuracy * 100, 1) if ai_service.model_accuracy else 0
            },
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Error getting system overview: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve system overview")

@analytics_router.get("/performance-trends")
async def get_performance_trends(
    hours: int = Query(24, ge=1, le=168),  # 1 hour to 1 week
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Get performance trends over time"""
    try:
        # This would typically query historical data
        # For now, we'll generate sample trend data
        
        from_time = datetime.utcnow() - timedelta(hours=hours)
        
        # Sample data generation for trends
        time_points = []
        delays = []
        throughput = []
        
        for i in range(min(hours, 24)):  # Max 24 data points
            time_point = from_time + timedelta(hours=i)
            time_points.append(time_point.isoformat())
            
            # Generate realistic sample data
            base_delay = 3.5 + (i % 6) * 0.8  # Simulate daily patterns
            delays.append(round(base_delay, 1))
            
            base_throughput = 85 + (i % 8) * 2.5
            throughput.append(round(base_throughput, 1))
        
        return {
            "time_range": f"{hours} hours",
            "data_points": len(time_points),
            "trends": {
                "timestamps": time_points,
                "average_delays": delays,
                "throughput_percentage": throughput
            }
        }
    except Exception as e:
        logger.error(f"Error getting performance trends: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve performance trends")

@analytics_router.get("/train-analysis")
async def get_train_analysis(
    train_type: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Get detailed train analysis"""
    try:
        query = db.query(Train)
        if train_type:
            query = query.filter(Train.train_type == train_type)
        
        trains = query.all()
        
        if not trains:
            return {"message": "No trains found", "analysis": {}}
        
        # Analysis by type
        type_analysis = {}
        for train in trains:
            t_type = train.train_type
            if t_type not in type_analysis:
                type_analysis[t_type] = {
                    "count": 0,
                    "total_delay": 0,
                    "total_speed": 0,
                    "running": 0,
                    "completed": 0
                }
            
            type_analysis[t_type]["count"] += 1
            type_analysis[t_type]["total_delay"] += train.delay
            type_analysis[t_type]["total_speed"] += train.speed
            
            if train.status == TrainStatus.RUNNING:
                type_analysis[t_type]["running"] += 1
            elif train.status == TrainStatus.COMPLETED:
                type_analysis[t_type]["completed"] += 1
        
        # Calculate averages
        for t_type, data in type_analysis.items():
            if data["count"] > 0:
                data["avg_delay"] = round(data["total_delay"] / data["count"], 2)
                data["avg_speed"] = round(data["total_speed"] / data["count"], 2)
                data["completion_rate"] = round((data["completed"] / data["count"]) * 100, 1)
        
        return {
            "total_trains_analyzed": len(trains),
            "filter_applied": train_type,
            "analysis_by_type": type_analysis,
            "overall_metrics": {
                "avg_delay": round(sum(t.delay for t in trains) / len(trains), 2),
                "avg_speed": round(sum(t.speed for t in trains) / len(trains), 2),
                "running_percentage": round(len([t for t in trains if t.status == TrainStatus.RUNNING]) / len(trains) * 100, 1)
            }
        }
    except Exception as e:
        logger.error(f"Error in train analysis: {e}")
        raise HTTPException(status_code=500, detail="Failed to perform train analysis")

@analytics_router.get("/predictions")
async def get_ai_predictions(
    train_id: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Get AI predictions for delays and congestion"""
    try:
        predictions = []
        
        if train_id:
            # Get prediction for specific train
            train = db.query(Train).filter(Train.train_id == train_id).first()
            if not train:
                raise HTTPException(status_code=404, detail="Train not found")
            
            features = {
                "hour": datetime.now().hour,
                "train_type": {"Express": 0, "Local": 1, "Freight": 2, "Special": 3}.get(train.train_type, 0),
                "priority": train.priority,
                "speed": train.speed,
                "traffic_density": 0.6,
                "track_congestion": 0.4
            }
            
            prediction = ai_service.predict_delay(features)
            predictions.append({
                "train_id": train_id,
                "current_delay": train.delay,
                **prediction
            })
        else:
            # Get predictions for all running trains
            running_trains = db.query(Train).filter(Train.status == TrainStatus.RUNNING).limit(10).all()
            
            for train in running_trains:
                features = {
                    "hour": datetime.now().hour,
                    "train_type": {"Express": 0, "Local": 1, "Freight": 2, "Special": 3}.get(train.train_type, 0),
                    "priority": train.priority,
                    "speed": train.speed,
                    "traffic_density": 0.6,
                    "track_congestion": 0.4
                }
                
                prediction = ai_service.predict_delay(features)
                predictions.append({
                    "train_id": train.train_id,
                    "current_delay": train.delay,
                    **prediction
                })
        
        return {
            "predictions": predictions,
            "model_info": ai_service.get_model_info(),
            "timestamp": datetime.utcnow().isoformat()
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting AI predictions: {e}")
        raise HTTPException(status_code=500, detail="Failed to get AI predictions")

@analytics_router.get("/alerts/summary")
async def get_alerts_summary(
    hours: int = Query(24, ge=1, le=168),
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Get summary of alerts over specified time period"""
    try:
        # This would query the alerts table in a real implementation
        # For now, return sample alert summary
        
        from_time = datetime.utcnow() - timedelta(hours=hours)
        
        alert_summary = {
            "time_period": f"Last {hours} hours",
            "total_alerts": 15,
            "by_severity": {
                "CRITICAL": 2,
                "HIGH": 5,
                "MEDIUM": 6,
                "LOW": 2
            },
            "by_type": {
                "COLLISION_RISK": 2,
                "DELAY_WARNING": 8,
                "SIGNAL_FAULT": 1,
                "CAPACITY_WARNING": 3,
                "SYSTEM_ERROR": 1
            },
            "resolved_alerts": 12,
            "pending_alerts": 3,
            "resolution_rate": 80.0
        }
        
        return alert_summary
    except Exception as e:
        logger.error(f"Error getting alerts summary: {e}")
        raise HTTPException(status_code=500, detail="Failed to get alerts summary")

@analytics_router.get("/export")
async def export_analytics_data(
    format: str = Query("json", regex="^(json|csv)$"),
    data_type: str = Query("overview", regex="^(overview|trains|tracks|signals|alerts)$"),
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Export analytics data in specified format"""
    try:
        if data_type == "trains":
            trains = db.query(Train).all()
            data = [
                {
                    "train_id": train.train_id,
                    "type": train.train_type,
                    "status": train.status,
                    "speed": train.speed,
                    "position": train.current_position,
                    "delay": train.delay,
                    "track": train.track_id
                }
                for train in trains
            ]
        elif data_type == "tracks":
            tracks = db.query(Track).all()
            data = [
                {
                    "track_id": track.track_id,
                    "name": track.track_name,
                    "type": track.track_type,
                    "length": track.length,
                    "capacity": track.capacity
                }
                for track in tracks
            ]
        else:
            # Default to overview
            data = await get_system_overview(db, current_user)
        
        if format == "csv":
            # In a real implementation, convert to CSV format
            return {"message": "CSV export would be implemented here", "data": data}
        else:
            return {
                "format": format,
                "data_type": data_type,
                "exported_at": datetime.utcnow().isoformat(),
                "data": data
            }
    except Exception as e:
        logger.error(f"Error exporting data: {e}")
        raise HTTPException(status_code=500, detail="Failed to export data")

# Combine routers for export
signals_router = router
__all__ = ['signals_router', 'analytics_router'] 