#!/usr/bin/env python3
"""
Background AI Model Training Script
This script can be run separately to pre-train AI models for faster startup
"""

import sys
import os
from pathlib import Path
import asyncio

# Add backend to path
backend_dir = Path(__file__).parent / "backend"
sys.path.insert(0, str(backend_dir))

async def main():
    """Train AI models in background"""
    try:
        print("🤖 Starting AI model training...")
        
        from services.ai_service import ai_service
        
        if ai_service.is_trained:
            print("✓ AI models already trained!")
            return
        
        # Train models asynchronously
        await ai_service.train_models()
        print("✓ AI models trained successfully!")
        print(f"Model accuracy: {ai_service.model_accuracy:.3f}")
        
    except Exception as e:
        print(f"✗ Error training models: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
