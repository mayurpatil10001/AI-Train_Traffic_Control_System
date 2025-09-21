# backend/services/__init__.py
"""Business logic services for the Railway Control System"""

from .database_service import db_service, get_db
from .ai_service import ai_service

# Import other services with try-except to handle missing dependencies
try:
    from .train_service import TrainService
except ImportError:
    TrainService = None

try:
    from .signal_services import SignalService
except ImportError:
    SignalService = None

try:
    from .auth_service import AuthService
except ImportError:
    AuthService = None

__all__ = [
    'db_service', 'get_db',
    'ai_service',
    'TrainService',
    'SignalService', 
    'AuthService'
]