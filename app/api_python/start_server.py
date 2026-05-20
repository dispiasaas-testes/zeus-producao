#!/usr/bin/env python3
"""
ZEUS SAAS - Server Startup Script
Initializes database and starts FastAPI server
"""
import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database import init_db
from seed import seed_database

def start():
    print("=" * 60)
    print("ZEUS SAAS - Central Intelligence Engine")
    print("=" * 60)
    
    print("\n[1/3] Initializing database...")
    init_db()
    print("Database ready!")
    
    print("\n[2/3] Seeding demo data...")
    seed_database()
    print("Demo data ready!")
    
    print("\n[3/3] Starting FastAPI server...")
    print("\nServer running at: http://localhost:8000")
    print("Swagger UI: http://localhost:8000/docs")
    print("ReDoc: http://localhost:8000/redoc")
    print("\nPress Ctrl+C to stop")
    print("=" * 60)
    
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)

if __name__ == "__main__":
    start()
