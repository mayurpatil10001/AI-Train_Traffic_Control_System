from sqlalchemy import create_engine, MetaData, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool
from typing import Generator
import logging
from contextlib import contextmanager
from ..config.settings import settings

logger = logging.getLogger(__name__)

class DatabaseService:
    def __init__(self):
        # Configure engine based on database type
        if settings.database_url.startswith("sqlite"):
            self.engine = create_engine(
                settings.database_url,
                connect_args={"check_same_thread": False},
                poolclass=StaticPool,
                echo=settings.database_echo
            )
        else:
            self.engine = create_engine(
                settings.database_url,
                echo=settings.database_echo
            )
        
        self.SessionLocal = sessionmaker(
            autocommit=False, 
            autoflush=False, 
            bind=self.engine
        )
        self.Base = declarative_base()
        
    def create_tables(self):
        """Create all database tables"""
        try:
            # Import all models to register them with Base
            from ..models import Base
            
            # Create all tables
            Base.metadata.create_all(bind=self.engine)
            
            logger.info("Database tables created successfully")
        except Exception as e:
            logger.error(f"Error creating database tables: {e}")
            raise
    
    def get_session(self) -> Generator[Session, None, None]:
        """Get database session"""
        session = self.SessionLocal()
        try:
            yield session
        except Exception as e:
            session.rollback()
            logger.error(f"Database session error: {e}")
            raise
        finally:
            session.close()
    
    @contextmanager
    def get_session_context(self):
        """Context manager for database sessions"""
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error(f"Database transaction error: {e}")
            raise
        finally:
            session.close()
    
    def health_check(self) -> bool:
        """Check database connectivity"""
        try:
            with self.get_session_context() as session:
                session.execute(text("SELECT 1"))
            return True
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            return False
    
    def initialize_default_data(self):
        """Initialize default tracks and sample data"""
        try:
            with self.get_session_context() as session:
                from ..models.track import Track, TrackType, TrackStatus
                from ..models.train import Train, TrainType, TrainStatus, Direction
                from ..models.signal import Signal, SignalStatus
                from datetime import datetime, timedelta
                import random
                
                # Check if data already exists
                existing_tracks = session.query(Track).count()
                if existing_tracks > 0:
                    logger.info("Default data already exists")
                    return
                
                # Create default tracks
                tracks_data = [
                    {
                        'track_id': 'MAIN_UP', 'track_name': 'Main Line UP', 
                        'length': 120, 'track_type': TrackType.MAIN, 
                        'capacity': 8, 'y_position': 0.3, 'max_speed': 160
                    },
                    {
                        'track_id': 'MAIN_DOWN', 'track_name': 'Main Line DOWN', 
                        'length': 120, 'track_type': TrackType.MAIN, 
                        'capacity': 8, 'y_position': -0.3, 'max_speed': 160
                    },
                    {
                        'track_id': 'LOOP_1', 'track_name': 'Loop Line 1', 
                        'length': 100, 'track_type': TrackType.LOOP, 
                        'capacity': 4, 'y_position': 0.8, 'max_speed': 120
                    },
                    {
                        'track_id': 'LOOP_2', 'track_name': 'Loop Line 2', 
                        'length': 100, 'track_type': TrackType.LOOP, 
                        'capacity': 4, 'y_position': -0.8, 'max_speed': 120
                    },
                    {
                        'track_id': 'SIDING_A', 'track_name': 'Siding A', 
                        'length': 80, 'track_type': TrackType.SIDING, 
                        'capacity': 2, 'y_position': 1.2, 'max_speed': 80
                    },
                    {
                        'track_id': 'SIDING_B', 'track_name': 'Siding B', 
                        'length': 80, 'track_type': TrackType.SIDING, 
                        'capacity': 2, 'y_position': -1.2, 'max_speed': 80
                    }
                ]
                
                for track_data in tracks_data:
                    track = Track(**track_data)
                    session.add(track)
                
                # Create signals for each track
                signal_positions = {
                    'MAIN_UP': [20, 50, 80, 110],
                    'MAIN_DOWN': [15, 45, 75, 105],
                    'LOOP_1': [25, 60, 90],
                    'LOOP_2': [30, 65, 85],
                    'SIDING_A': [20, 60],
                    'SIDING_B': [25, 55]
                }
                
                for track_id, positions in signal_positions.items():
                    for i, pos in enumerate(positions):
                        signal = Signal(
                            signal_id=f"{track_id}_SIG_{i+1}",
                            track_id=track_id,
                            position=pos,
                            status=SignalStatus.GREEN
                        )
                        session.add(signal)
                
                # Create sample trains
                sample_trains = [
                    {
                        'train_id': 'EXP001', 'train_type': TrainType.EXPRESS, 'priority': 1,
                        'speed': 130, 'current_position': 5, 'destination': 115,
                        'scheduled_time': datetime.now() + timedelta(minutes=30),
                        'track_id': 'MAIN_UP', 'direction': Direction.UP,
                        'passenger_count': 450, 'crew_size': 3
                    },
                    {
                        'train_id': 'EXP002', 'train_type': TrainType.EXPRESS, 'priority': 1,
                        'speed': 125, 'current_position': 25, 'destination': 115,
                        'scheduled_time': datetime.now() + timedelta(minutes=45),
                        'track_id': 'MAIN_UP', 'direction': Direction.UP,
                        'passenger_count': 380, 'crew_size': 3, 'delay': 2
                    },
                    {
                        'train_id': 'LOC003', 'train_type': TrainType.LOCAL, 'priority': 3,
                        'speed': 90, 'current_position': 45, 'destination': 110,
                        'scheduled_time': datetime.now() + timedelta(minutes=60),
                        'track_id': 'MAIN_UP', 'direction': Direction.UP,
                        'passenger_count': 200, 'crew_size': 2, 'delay': 1
                    },
                    {
                        'train_id': 'EXP011', 'train_type': TrainType.EXPRESS, 'priority': 1,
                        'speed': 120, 'current_position': 110, 'destination': 5,
                        'scheduled_time': datetime.now() + timedelta(minutes=20),
                        'track_id': 'MAIN_DOWN', 'direction': Direction.DOWN,
                        'passenger_count': 420, 'crew_size': 3
                    },
                    {
                        'train_id': 'FRT012', 'train_type': TrainType.FREIGHT, 'priority': 4,
                        'speed': 70, 'current_position': 95, 'destination': 10,
                        'scheduled_time': datetime.now() + timedelta(hours=1),
                        'track_id': 'MAIN_DOWN', 'direction': Direction.DOWN,
                        'cargo_weight': 1500, 'crew_size': 2, 'delay': 5
                    }
                ]
                
                for train_data in sample_trains:
                    train = Train(**train_data)
                    session.add(train)
                
                session.commit()
                logger.info("Default data initialized successfully")
                
        except Exception as e:
            logger.error(f"Error initializing default data: {e}")
            raise

# Global database service instance
db_service = DatabaseService()

# Dependency for FastAPI
def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency to get database session"""
    yield from db_service.get_session()