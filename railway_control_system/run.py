#!/usr/bin/env python3
"""
Railway Control System - Main Application Entry Point
Smart India Hackathon - TECH TRIBE 2

This file serves as the main entry point for the AI Railway Traffic Control System.
It initializes the FastAPI application with all necessary configurations.
"""

import os
import sys
import asyncio
import logging
from pathlib import Path

# Add the backend directory to Python path
backend_dir = Path(__file__).parent / "backend"
sys.path.insert(0, str(backend_dir))

try:
    import uvicorn
    from backend.app import create_app
    from backend.config.settings import settings
    from backend.services.database_service import db_service
except ImportError as e:
    print(f"Error importing required modules: {e}")
    print("Please install requirements: pip install -r requirements.txt")
    sys.exit(1)

def setup_logging():
    """Setup logging configuration"""
    # Create logs directory if it doesn't exist
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    
    logging.basicConfig(
        level=getattr(logging, settings.log_level),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[
            logging.FileHandler(settings.log_file),
            logging.StreamHandler(sys.stdout)
        ]
    )

def check_dependencies():
    """Check if all required dependencies are available"""
    required_modules = [
        'fastapi', 'uvicorn', 'sqlalchemy', 'pandas', 
        'numpy', 'sklearn', 'plotly', 'websockets'
    ]
    
    missing_modules = []
    for module in required_modules:
        try:
            __import__(module)
        except ImportError:
            missing_modules.append(module)
    
    if missing_modules:
        print("Missing required modules:")
        for module in missing_modules:
            print(f"  - {module}")
        print("\nInstall missing modules with: pip install -r requirements.txt")
        return False
    
    return True

def check_directories():
    """Create necessary directories if they don't exist"""
    directories = [
        "frontend/assets/css",
        "frontend/assets/js",
        "frontend/assets/images",
        "backend/models",
        "logs",
        "models"
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)

async def initialize_database():
    """Initialize database with tables and default data"""
    try:
        print("Initializing database...")
        
        # Create tables
        db_service.create_tables()
        print("✓ Database tables created")
        
        # Initialize default data
        db_service.initialize_default_data()
        print("✓ Default data initialized")
        
        # Test database connection
        if db_service.health_check():
            print("✓ Database connection verified")
        else:
            print("✗ Database connection failed")
            return False
            
        return True
        
    except Exception as e:
        print(f"✗ Database initialization failed: {e}")
        return False

def print_startup_info():
    """Print application startup information"""
    print("\n" + "="*60)
    print("🚂 AI RAILWAY TRAFFIC CONTROL SYSTEM")
    print("Smart India Hackathon - TECH TRIBE 2")
    print("="*60)
    print(f"Version: {settings.app_version}")
    print(f"Environment: {'Development' if settings.debug else 'Production'}")
    print(f"Database: {settings.database_url}")
    print(f"Host: {settings.host}:{settings.port}")
    print("="*60)

def print_urls():
    """Print accessible URLs"""
    base_url = f"http://{settings.host}:{settings.port}"
    
    print("\n📍 Application URLs:")
    print(f"  Main Dashboard: {base_url}")
    print(f"  API Documentation: {base_url}/api/docs")
    print(f"  Alternative API Docs: {base_url}/api/redoc")
    print(f"  Health Check: {base_url}/api/health")
    print(f"  WebSocket: ws://{settings.host}:{settings.port}/ws/[user_id]")

async def main():
    """Main application entry point"""
    print_startup_info()
    
    # Setup logging
    setup_logging()
    logger = logging.getLogger(__name__)
    logger.info("Starting Railway Control System...")
    
    # Check dependencies
    if not check_dependencies():
        sys.exit(1)
    
    # Create necessary directories
    check_directories()
    logger.info("Directory structure verified")
    
    # Initialize database
    if not await initialize_database():
        logger.error("Failed to initialize database")
        sys.exit(1)
    
    # Create FastAPI app
    app = create_app()
    logger.info("FastAPI application created")
    
    # Print URLs
    print_urls()
    
    # Start the server
    print(f"\n🚀 Starting server on {settings.host}:{settings.port}")
    print("Press Ctrl+C to stop the server")
    print("\n" + "="*60 + "\n")
    
    try:
        config = uvicorn.Config(
            app=app,
            host=settings.host,
            port=settings.port,
            reload=settings.debug,
            log_level=settings.log_level.lower(),
            access_log=True
        )
        server = uvicorn.Server(config)
        await server.serve()
        
    except KeyboardInterrupt:
        logger.info("Server stopped by user")
        print("\n🛑 Server stopped gracefully")
        
    except Exception as e:
        logger.error(f"Server error: {e}")
        print(f"\n❌ Server error: {e}")
        sys.exit(1)

def run_development():
    """Run the application in development mode"""
    if __name__ == "__main__":
        try:
            # For Python 3.7+ compatibility
            if sys.platform == "win32":
                asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
            
            asyncio.run(main())
            
        except KeyboardInterrupt:
            print("\n🛑 Development server stopped")
        except Exception as e:
            print(f"\n❌ Fatal error: {e}")
            sys.exit(1)

def create_production_app():
    """Create app for production WSGI servers"""
    setup_logging()
    check_directories()
    return create_app()

if __name__ == "__main__":
    run_development()