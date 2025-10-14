"""
eBay Inventory Mapping - Database Connection Management.

Production-ready database connection with connection pooling, session management,
and health checks. Uses SQLAlchemy 2.0+ patterns.

Architecture: Wrapper → Database Layer
Quality: Production-ready, connection pooling, error handling
"""

from __future__ import annotations

import logging
from contextlib import contextmanager
from typing import Generator, Optional

from sqlalchemy import create_engine, event, pool, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import SQLAlchemyError, OperationalError

from .config import get_ebay_inventory_config
from .models import Base

logger = logging.getLogger("app.wrappers.ebay_inventory.database")

# ============================================================================
# GLOBAL DATABASE INSTANCES
# ============================================================================

_engine: Optional[Engine] = None
_SessionLocal: Optional[sessionmaker] = None

# ============================================================================
# ENGINE CREATION
# ============================================================================

def create_database_engine() -> Engine:
    """
    Create SQLAlchemy engine with connection pooling.
    
    Features:
    - QueuePool for connection pooling
    - pool_pre_ping for connection health checks
    - Configurable pool size and overflow
    - Connection timeout handling
    
    Returns:
        SQLAlchemy Engine instance
    """
    config = get_ebay_inventory_config()
    
    logger.info(
        f"Creating database engine: "
        f"pool_size={config.database_pool_size}, "
        f"max_overflow={config.database_max_overflow}, "
        f"timeout={config.database_pool_timeout}s"
    )
    
    engine = create_engine(
        config.database_url,
        poolclass=pool.QueuePool,
        pool_size=config.database_pool_size,
        max_overflow=config.database_max_overflow,
        pool_timeout=config.database_pool_timeout,
        pool_pre_ping=True,  # Verify connections before using
        pool_recycle=3600,  # Recycle connections after 1 hour
        echo=config.database_echo,  # Log SQL queries (debug only)
        future=True,  # SQLAlchemy 2.0 style
    )
    
    # Add connection pool event listeners
    @event.listens_for(engine, "connect")
    def receive_connect(dbapi_conn, connection_record):
        """Log new database connections."""
        logger.debug("New database connection established")
    
    @event.listens_for(engine, "checkout")
    def receive_checkout(dbapi_conn, connection_record, connection_proxy):
        """Log connection checkouts from pool."""
        logger.debug("Connection checked out from pool")
    
    @event.listens_for(engine, "checkin")
    def receive_checkin(dbapi_conn, connection_record):
        """Log connection returns to pool."""
        logger.debug("Connection returned to pool")
    
    logger.info("Database engine created successfully")
    return engine


def get_engine() -> Engine:
    """
    Get or create database engine (singleton).
    
    Returns:
        SQLAlchemy Engine instance
    """
    global _engine
    
    if _engine is None:
        _engine = create_database_engine()
    
    return _engine


def get_session_factory() -> sessionmaker:
    """
    Get or create session factory (singleton).
    
    Returns:
        SQLAlchemy sessionmaker instance
    """
    global _SessionLocal
    
    if _SessionLocal is None:
        engine = get_engine()
        _SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=engine,
            future=True,  # SQLAlchemy 2.0 style
        )
        logger.info("Session factory created successfully")
    
    return _SessionLocal


# ============================================================================
# SESSION MANAGEMENT
# ============================================================================

@contextmanager
def get_db() -> Generator[Session, None, None]:
    """
    Get database session (context manager).
    
    Usage:
        with get_db() as db:
            item = db.query(EbayInventoryItem).first()
    
    Features:
    - Automatic commit on success
    - Automatic rollback on error
    - Automatic session cleanup
    
    Yields:
        SQLAlchemy Session instance
    """
    SessionLocal = get_session_factory()
    db = SessionLocal()
    
    try:
        yield db
        db.commit()
        logger.debug("Database transaction committed")
    except Exception as e:
        db.rollback()
        logger.error(f"Database transaction rolled back: {e}")
        raise
    finally:
        db.close()
        logger.debug("Database session closed")


async def get_db_session() -> Generator[Session, None, None]:
    """
    Get database session (FastAPI dependency).
    
    Usage:
        @router.get("/items")
        async def get_items(db: Session = Depends(get_db_session)):
            items = db.query(EbayInventoryItem).all()
            return items
    
    Features:
    - Automatic session cleanup
    - No automatic commit (manual control)
    
    Yields:
        SQLAlchemy Session instance
    """
    SessionLocal = get_session_factory()
    db = SessionLocal()
    
    try:
        yield db
    finally:
        db.close()
        logger.debug("Database session closed (FastAPI dependency)")


# ============================================================================
# DATABASE INITIALIZATION
# ============================================================================

def init_db() -> None:
    """
    Initialize database (create tables).
    
    Creates all tables defined in models.py if they don't exist.
    Safe to call multiple times (idempotent).
    """
    try:
        engine = get_engine()
        logger.info("Creating database tables...")
        Base.metadata.create_all(bind=engine)
        logger.info("✅ Database tables created successfully")
    except Exception as e:
        logger.error(f"Failed to create database tables: {e}")
        raise


def drop_db() -> None:
    """
    Drop all database tables.
    
    WARNING: This will delete all data!
    Only use in development/testing.
    """
    config = get_ebay_inventory_config()
    
    if config.is_production:
        raise RuntimeError(
            "Cannot drop database in production environment! "
            "Set EBAY_INVENTORY_EBAY_ENVIRONMENT=sandbox to allow this operation."
        )
    
    try:
        engine = get_engine()
        logger.warning("Dropping all database tables...")
        Base.metadata.drop_all(bind=engine)
        logger.warning("⚠️  All database tables dropped")
    except Exception as e:
        logger.error(f"Failed to drop database tables: {e}")
        raise


# ============================================================================
# HEALTH CHECKS
# ============================================================================

async def check_database_health() -> bool:
    """
    Check database health.
    
    Performs a simple query to verify database connectivity.
    
    Returns:
        True if database is healthy, False otherwise
    """
    try:
        engine = get_engine()
        
        with engine.connect() as conn:
            # Execute simple query
            result = conn.execute(text("SELECT 1"))
            result.fetchone()
        
        logger.debug("Database health check: OK")
        return True
        
    except OperationalError as e:
        logger.error(f"Database health check failed (operational error): {e}")
        return False
    except SQLAlchemyError as e:
        logger.error(f"Database health check failed (SQLAlchemy error): {e}")
        return False
    except Exception as e:
        logger.error(f"Database health check failed (unexpected error): {e}")
        return False


def get_database_stats() -> dict:
    """
    Get database connection pool statistics.
    
    Returns:
        Dictionary with pool statistics
    """
    try:
        engine = get_engine()
        pool_obj = engine.pool
        
        stats = {
            "pool_size": pool_obj.size(),
            "checked_in_connections": pool_obj.checkedin(),
            "checked_out_connections": pool_obj.checkedout(),
            "overflow_connections": pool_obj.overflow(),
            "total_connections": pool_obj.size() + pool_obj.overflow(),
        }
        
        logger.debug(f"Database pool stats: {stats}")
        return stats
        
    except Exception as e:
        logger.error(f"Failed to get database stats: {e}")
        return {
            "error": str(e)
        }


# ============================================================================
# CLEANUP
# ============================================================================

def close_database() -> None:
    """
    Close database connections and cleanup resources.
    
    Should be called on application shutdown.
    """
    global _engine, _SessionLocal
    
    try:
        if _engine is not None:
            logger.info("Closing database connections...")
            _engine.dispose()
            _engine = None
            _SessionLocal = None
            logger.info("✅ Database connections closed")
    except Exception as e:
        logger.error(f"Error closing database connections: {e}")


__all__ = [
    "get_engine",
    "get_session_factory",
    "get_db",
    "get_db_session",
    "init_db",
    "drop_db",
    "check_database_health",
    "get_database_stats",
    "close_database",
]

