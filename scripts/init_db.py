"""Database initialization script."""

import asyncio
import logging
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import Settings
from core.database.connection import DatabaseConnection
from core.database.models import Base, Trip, FlightBooking, HotelBooking, Itinerary

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def init_database_sync():
    """Initialize database tables."""
    try:
        # Load settings
        settings = Settings()
        
        logger.info("🚀 Initializing AI Trip Planner Database...")
        logger.info(f"📦 Using database: {settings.database.database_url.split(':')[0]}")
        
        # Initialize database connection
        db = DatabaseConnection()
        db.initialize(database_url=settings.database.database_url)
        
        logger.info("Database connection initialized")
        
        # Create all tables using the built-in method
        db.create_tables_sync()
        
        logger.info("\n📊 Table Details:")
        logger.info("  • trips: Stores trip plans with destinations, budget, dates")
        logger.info("  • flight_bookings: Stores flight reservation details")
        logger.info("  • hotel_bookings: Stores hotel reservation details")
        logger.info("  • itineraries: Stores day-by-day travel plans")
        
    except Exception as e:
        logger.error(f"❌ Database initialization failed: {e}")
        raise


if __name__ == "__main__":
    print("=" * 80)
    print("MiniClaw AI Trip Planner - Database Initialization")
    print("=" * 80)
    print()
    
    try:
        init_database_sync()
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        sys.exit(1)
    
    print()
    print("=" * 80)
    print("✅ Database initialization complete!")
    print("=" * 80)
    print()
    print("🎉 Ready to start trip planning!")
    print("\nNext steps:")
    print("  1. Run tests: uv run python test_trip_planner.py")
    print("  2. Start CLI: uv run python scripts/chat_cli.py")
    print("  3. Try: 'Plan a trip to Paris for 7 days'")
    print()
