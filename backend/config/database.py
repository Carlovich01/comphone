"""
Database connection configuration using databases library with aiomysql driver
"""
from databases import Database
from .settings import settings

# Create database instance
db = Database(settings.DATABASE_URL)


async def connect_db():
    """Connect to the database on application startup"""
    try:
        await db.connect()
        print(f"[OK] Connected to database: {settings.DB_NAME}")
    except Exception as e:
        print(f"[ERROR] Failed to connect to database: {e}")
        raise


async def disconnect_db():
    """Disconnect from the database on application shutdown"""
    try:
        await db.disconnect()
        print("[OK] Disconnected from database")
    except Exception as e:
        print(f"[WARNING] Error disconnecting from database: {e}")
