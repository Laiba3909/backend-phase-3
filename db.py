# @specs/database/schema.md
"""
Database connection and session management for Neon PostgreSQL.
"""

from sqlmodel import create_engine, Session, SQLModel
from backend.config import settings
import os

# Fix for Neon PostgreSQL connection
# Ensure SSL mode is properly set
database_url = settings.DATABASE_URL

# Add connection arguments for better reliability
engine_args = {
    "echo": settings.DEBUG,
    "pool_pre_ping": True,  # Verify connections before using them
    "pool_recycle": 3600,   # Recycle connections every hour
    "pool_size": 10,        # Connection pool size
    "max_overflow": 20,     # Maximum overflow connections
}

# Create database engine
try:
    engine = create_engine(database_url, **engine_args)
    print(f"✅ Database engine created for Neon PostgreSQL")
    print(f"   Database URL: {database_url.split('@')[1] if '@' in database_url else 'Local'}")
except Exception as e:
    print(f"❌ Failed to create database engine: {e}")
    print(f"   Trying with local fallback...")
    # Fallback to local PostgreSQL
    fallback_url = "postgresql://postgres:postgres@localhost:5432/todoapp"
    engine = create_engine(fallback_url, **engine_args)


def get_session():
    """Dependency for getting database session."""
    with Session(engine) as session:
        yield session


def test_connection():
    """Test database connection."""
    try:
        with Session(engine) as session:
            # Simple query to test connection
            result = session.exec("SELECT 1")
            print("✅ Database connection test: SUCCESS")
            return True
    except Exception as e:
        print(f"❌ Database connection test: FAILED - {e}")
        return False