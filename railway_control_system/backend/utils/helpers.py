"""
Utility functions and helper methods for the Railway Control System
"""

import re
import json
import hashlib
import secrets
from typing import Dict, List, Any, Optional, Union
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import logging
from pathlib import Path
import asyncio
from functools import wraps
import time

logger = logging.getLogger(__name__)

# Data validation helpers
def validate_train_id(train_id: str) -> bool:
    """Validate train ID format (3-20 alphanumeric characters)"""
    pattern = r'^[A-Z0-9]{3,20}$'
    return bool(re.match(pattern, train_id))

def validate_track_id(track_id: str) -> bool:
    """Validate track ID format"""
    pattern = r'^[A-Z_]{3,20}$'
    return bool(re.match(pattern, track_id))

def validate_signal_id(signal_id: str) -> bool:
    """Validate signal ID format"""
    pattern = r'^[A-Z_0-9]{5,30}$'
    return bool(re.match(pattern, signal_id))

def validate_coordinates(lat: float, lon: float) -> bool:
    """Validate GPS coordinates"""
    return -90 <= lat <= 90 and -180 <= lon <= 180

def validate_speed(speed: float) -> bool:
    """Validate train speed (0-300 km/h)"""
    return 0 <= speed <= 300

def validate_position(position: float, track_length: float) -> bool:
    """Validate position on track"""
    return 0 <= position <= track_length

# Data formatting helpers
def format_duration(seconds: float) -> str:
    """Format duration in seconds to human readable format"""
    if seconds < 60:
        return f"{seconds:.1f}s"
    elif seconds < 3600:
        minutes = seconds / 60
        return f"{minutes:.1f}m"
    else:
        hours = seconds / 3600
        return f"{hours:.1f}h"

def format_distance(distance_km: float) -> str:
    """Format distance in kilometers"""
    if distance_km < 1:
        meters = distance_km * 1000
        return f"{meters:.0f}m"
    else:
        return f"{distance_km:.1f}km"

def format_speed(speed_kmh: float) -> str:
    """Format speed in km/h"""
    return f"{speed_kmh:.1f} km/h"

def format_timestamp(timestamp: Union[datetime, str]) -> str:
    """Format timestamp to ISO format"""
    if isinstance(timestamp, str):
        return timestamp
    return timestamp.isoformat()

def parse_timestamp(timestamp_str: str) -> datetime:
    """Parse ISO timestamp string to datetime"""
    try:
        return datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
    except ValueError:
        return datetime.utcnow()

# Calculation helpers
def calculate_distance(pos1: float, pos2: float) -> float:
    """Calculate distance between two positions"""
    return abs(pos1 - pos2)

def calculate_eta(current_pos: float, destination: float, speed: float) -> Optional[datetime]:
    """Calculate estimated time of arrival"""
    if speed <= 0:
        return None
    
    distance = abs(destination - current_pos)
    time_hours = distance / speed
    
    return datetime.utcnow() + timedelta(hours=time_hours)

def calculate_delay(scheduled_time: datetime, actual_time: Optional[datetime] = None) -> float:
    """Calculate delay in minutes"""
    if actual_time is None:
        actual_time = datetime.utcnow()
    
    delay_seconds = (actual_time - scheduled_time).total_seconds()
    return max(0, delay_seconds / 60)  # Return delay in minutes, minimum 0

def calculate_track_utilization(current_trains: int, capacity: int) -> float:
    """Calculate track utilization percentage"""
    if capacity <= 0:
        return 0.0
    return min(100.0, (current_trains / capacity) * 100)

def calculate_average_speed(distance: float, time_hours: float) -> float:
    """Calculate average speed"""
    if time_hours <= 0:
        return 0.0
    return distance / time_hours

# Risk assessment helpers
def assess_collision_risk(train1_pos: float, train2_pos: float, 
                         train1_speed: float, train2_speed: float,
                         min_distance: float = 3.0) -> Dict[str, Any]:
    """Assess collision risk between two trains"""
    current_distance = abs(train1_pos - train2_pos)
    
    # Calculate time to collision if trains are approaching
    relative_speed = train1_speed + train2_speed
    if relative_speed > 0 and current_distance > 0:
        time_to_collision = current_distance / relative_speed
    else:
        time_to_collision = float('inf')
    
    # Determine risk level
    if current_distance < min_distance:
        risk_level = "CRITICAL"
        severity = 4
    elif current_distance < min_distance * 2:
        risk_level = "HIGH"
        severity = 3
    elif time_to_collision < 0.5:  # 30 minutes
        risk_level = "MEDIUM"
        severity = 2
    else:
        risk_level = "LOW"
        severity = 1
    
    return {
        "risk_level": risk_level,
        "severity": severity,
        "current_distance": current_distance,
        "time_to_collision_hours": time_to_collision,
        "safe_distance": min_distance,
        "recommendation": get_collision_recommendation(risk_level)
    }

def get_collision_recommendation(risk_level: str) -> str:
    """Get recommendation based on collision risk"""
    recommendations = {
        "CRITICAL": "EMERGENCY STOP - Immediate action required",
        "HIGH": "Reduce speed and increase monitoring",
        "MEDIUM": "Monitor closely and prepare for intervention",
        "LOW": "Continue normal operations"
    }
    return recommendations.get(risk_level, "Unknown risk level")

def assess_delay_risk(current_delay: float, scheduled_buffer: float = 5.0) -> Dict[str, Any]:
    """Assess delay risk and impact"""
    if current_delay <= scheduled_buffer:
        risk_level = "LOW"
        impact = "Minimal"
    elif current_delay <= scheduled_buffer * 2:
        risk_level = "MEDIUM"
        impact = "Moderate"
    elif current_delay <= scheduled_buffer * 3:
        risk_level = "HIGH"
        impact = "Significant"
    else:
        risk_level = "CRITICAL"
        impact = "Severe"
    
    return {
        "risk_level": risk_level,
        "impact": impact,
        "delay_minutes": current_delay,
        "buffer_exceeded": current_delay > scheduled_buffer,
        "recovery_time_estimate": current_delay * 1.5  # Rough estimate
    }

# Data processing helpers
def clean_train_data(data: Dict) -> Dict:
    """Clean and standardize train data"""
    cleaned = {}
    
    # Required fields with defaults
    cleaned['train_id'] = str(data.get('train_id', '')).upper()
    cleaned['speed'] = max(0, float(data.get('speed', 0)))
    cleaned['current_position'] = max(0, float(data.get('current_position', 0)))
    cleaned['delay'] = max(0, float(data.get('delay', 0)))
    
    # Optional fields
    if 'destination' in data:
        cleaned['destination'] = max(0, float(data['destination']))
    
    if 'priority' in data:
        cleaned['priority'] = max(1, min(5, int(data['priority'])))
    
    # Timestamps
    if 'scheduled_time' in data:
        cleaned['scheduled_time'] = parse_timestamp(data['scheduled_time'])
    
    return cleaned

def aggregate_track_metrics(trains_data: List[Dict]) -> Dict[str, Any]:
    """Aggregate metrics for track performance"""
    if not trains_data:
        return {}
    
    total_trains = len(trains_data)
    running_trains = len([t for t in trains_data if t.get('status') == 'Running'])
    
    delays = [t.get('delay', 0) for t in trains_data]
    speeds = [t.get('speed', 0) for t in trains_data if t.get('speed', 0) > 0]
    
    return {
        'total_trains': total_trains,
        'running_trains': running_trains,
        'completion_rate': ((total_trains - running_trains) / total_trains) * 100 if total_trains > 0 else 0,
        'average_delay': sum(delays) / len(delays) if delays else 0,
        'max_delay': max(delays) if delays else 0,
        'average_speed': sum(speeds) / len(speeds) if speeds else 0,
        'on_time_percentage': len([d for d in delays if d <= 5]) / len(delays) * 100 if delays else 100
    }

# Security helpers
def generate_secure_token(length: int = 32) -> str:
    """Generate secure random token"""
    return secrets.token_urlsafe(length)

def hash_data(data: str) -> str:
    """Create SHA-256 hash of data"""
    return hashlib.sha256(data.encode()).hexdigest()

def validate_api_key(api_key: str, valid_keys: List[str]) -> bool:
    """Validate API key"""
    return api_key in valid_keys

# File operations helpers
def ensure_directory(path: Union[str, Path]) -> Path:
    """Ensure directory exists"""
    path_obj = Path(path)
    path_obj.mkdir(parents=True, exist_ok=True)
    return path_obj

def save_json_file(data: Any, filepath: Union[str, Path]) -> bool:
    """Save data to JSON file"""
    try:
        filepath = Path(filepath)
        ensure_directory(filepath.parent)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, default=str)
        return True
    except Exception as e:
        logger.error(f"Error saving JSON file {filepath}: {e}")
        return False

def load_json_file(filepath: Union[str, Path]) -> Optional[Any]:
    """Load data from JSON file"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Error loading JSON file {filepath}: {e}")
        return None

# Performance helpers
def performance_timer(func):
    """Decorator to measure function execution time"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.time()
        result = func(*args, **kwargs)
        end_time = time.time()
        
        execution_time = end_time - start_time
        logger.debug(f"{func.__name__} executed in {execution_time:.3f} seconds")
        
        return result
    return wrapper

async def async_performance_timer(func):
    """Decorator to measure async function execution time"""
    @wraps(func)
    async def wrapper(*args, **kwargs):
        start_time = time.time()
        result = await func(*args, **kwargs)
        end_time = time.time()
        
        execution_time = end_time - start_time
        logger.debug(f"{func.__name__} executed in {execution_time:.3f} seconds")
        
        return result
    return wrapper

def batch_process(items: List[Any], batch_size: int = 100, 
                  processor_func: callable = None) -> List[Any]:
    """Process items in batches"""
    if not processor_func:
        return items
    
    results = []
    for i in range(0, len(items), batch_size):
        batch = items[i:i + batch_size]
        batch_results = [processor_func(item) for item in batch]
        results.extend(batch_results)
    
    return results

# Notification helpers
def create_alert_message(alert_type: str, details: Dict) -> Dict[str, Any]:
    """Create standardized alert message"""
    timestamp = datetime.utcnow()
    
    message_templates = {
        "COLLISION_RISK": "Collision risk detected between trains {train1} and {train2}",
        "DELAY_WARNING": "Train {train_id} experiencing delay of {delay:.1f} minutes",
        "SIGNAL_FAULT": "Signal {signal_id} fault detected on track {track_id}",
        "CAPACITY_WARNING": "Track {track_id} approaching capacity: {utilization:.1f}%",
        "EMERGENCY": "Emergency situation detected: {reason}"
    }
    
    template = message_templates.get(alert_type, "Alert: {details}")
    message = template.format(**details)
    
    return {
        "alert_type": alert_type,
        "message": message,
        "details": details,
        "timestamp": timestamp.isoformat(),
        "severity": determine_alert_severity(alert_type, details),
        "requires_action": alert_requires_action(alert_type)
    }

def determine_alert_severity(alert_type: str, details: Dict) -> str:
    """Determine alert severity based on type and details"""
    severity_map = {
        "COLLISION_RISK": "CRITICAL",
        "EMERGENCY": "CRITICAL",
        "SIGNAL_FAULT": "HIGH",
        "DELAY_WARNING": "MEDIUM" if details.get('delay', 0) > 10 else "LOW",
        "CAPACITY_WARNING": "HIGH" if details.get('utilization', 0) > 90 else "MEDIUM"
    }
    
    return severity_map.get(alert_type, "MEDIUM")

def alert_requires_action(alert_type: str) -> bool:
    """Check if alert type requires immediate action"""
    action_required = {
        "COLLISION_RISK", "EMERGENCY", "SIGNAL_FAULT"
    }
    return alert_type in action_required

# Data export helpers
def export_to_csv(data: List[Dict], filename: str, columns: Optional[List[str]] = None) -> bool:
    """Export data to CSV file"""
    try:
        import csv
        
        if not data:
            return False
        
        if not columns:
            columns = list(data[0].keys())
        
        with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=columns)
            writer.writeheader()
            
            for row in data:
                # Filter row to only include specified columns
                filtered_row = {k: v for k, v in row.items() if k in columns}
                writer.writerow(filtered_row)
        
        return True
    except Exception as e:
        logger.error(f"Error exporting to CSV {filename}: {e}")
        return False

# Configuration helpers
def parse_environment_variable(var_name: str, default_value: Any, var_type: type = str) -> Any:
    """Parse environment variable with type conversion"""
    import os
    
    value = os.getenv(var_name, default_value)
    
    try:
        if var_type == bool:
            return str(value).lower() in ('true', '1', 'yes', 'on')
        elif var_type == list:
            return [item.strip() for item in str(value).split(',')]
        else:
            return var_type(value)
    except (ValueError, TypeError):
        logger.warning(f"Invalid environment variable {var_name}={value}, using default: {default_value}")
        return default_value

# Health check helpers
def check_service_health(service_url: str, timeout: int = 5) -> Dict[str, Any]:
    """Check health of external service"""
    import requests
    
    try:
        response = requests.get(f"{service_url}/health", timeout=timeout)
        
        return {
            "service_url": service_url,
            "status": "healthy" if response.status_code == 200 else "unhealthy",
            "response_time_ms": response.elapsed.total_seconds() * 1000,
            "status_code": response.status_code,
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        return {
            "service_url": service_url,
            "status": "error",
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }

# Memory usage helpers
def get_memory_usage() -> Dict[str, Any]:
    """Get current memory usage"""
    try:
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        memory_info = process.memory_info()
        
        return {
            "rss_mb": memory_info.rss / 1024 / 1024,  # Resident Set Size
            "vms_mb": memory_info.vms / 1024 / 1024,  # Virtual Memory Size
            "percent": process.memory_percent(),
            "available_mb": psutil.virtual_memory().available / 1024 / 1024
        }
    except ImportError:
        return {"error": "psutil not installed"}
    except Exception as e:
        return {"error": str(e)}