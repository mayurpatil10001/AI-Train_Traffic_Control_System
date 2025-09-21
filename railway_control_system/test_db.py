#!/usr/bin/env python3
"""Test database connectivity"""

import sys
import os
from pathlib import Path

# Add backend to path
backend_dir = Path(__file__).parent / "backend"
sys.path.insert(0, str(backend_dir))

try:
    from config.settings import settings
    print(f"✓ Settings loaded: {settings.database_url}")
    
    from models import Base
    print("✓ Models imported successfully")
    
    from sqlalchemy import create_engine, text
    from sqlalchemy.orm import sessionmaker
    
    # Create engine
    engine = create_engine(
        settings.database_url,
        connect_args={"check_same_thread": False},
        echo=True
    )
    print("✓ Engine created")
    
    # Create tables
    Base.metadata.create_all(bind=engine)
    print("✓ Tables created successfully")
    
    # Test connection
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()
    result = session.execute(text("SELECT 1")).fetchone()
    session.close()
    print(f"✓ Database connection test successful: {result}")
    
except Exception as e:
    print(f"✗ Error: {e}")
    import traceback
    traceback.print_exc()
