"""
Database configuration and models for BrainStormer OS
Uses SQLite with SQLAlchemy ORM
"""

import os
import uuid
from datetime import datetime
from typing import Optional, List, Dict, Any
from contextlib import asynccontextmanager

from sqlalchemy import create_engine, Column, String, Text, JSON, DateTime, Integer, Float, Boolean, ForeignKey, Enum
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship, scoped_session
from sqlalchemy.sql import func

from backend.models import ProjectStatus, TestStatus, FailureReason, IdeaType

# SQLAlchemy base
Base = declarative_base()


# Database models
class DBProject(Base):
    """Project database model"""
    __tablename__ = "projects"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String(200), nullable=False)
    description = Column(Text, default="")
    constraints = Column(JSON, default=[])
    objectives = Column(JSON, default=[])
    axes = Column(JSON, default=[])
    wildcards = Column(JSON, default=[])
    test_tools = Column(JSON, default=[])
    
    # Device connection fields
    device_type = Column(String(50), nullable=True)  # Steam Deck, PC, Server, Custom, etc.
    device_host = Column(String(255), nullable=True)  # IP address or hostname
    device_port = Column(Integer, default=22)  # SSH port, default 22
    device_user = Column(String(100), nullable=True)  # SSH username
    device_auth_type = Column(String(20), default="password")  # password, key, none
    device_password = Column(String(255), nullable=True)  # Encrypted in production
    device_key_path = Column(String(500), nullable=True)  # Path to SSH key
    
    # Custom commands for setup and measurement
    setup_commands = Column(JSON, default=[])  # List of commands to run before test
    measure_commands = Column(JSON, default=[])  # List of commands to get metrics
    cleanup_commands = Column(JSON, default=[])  # List of commands to run after test
    
    status = Column(Enum(ProjectStatus), default=ProjectStatus.PENDING)
    current_test = Column(String(36), nullable=True)
    progress = Column(String(50), default="0/0")
    best_solution = Column(JSON, default=None)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    tests = relationship("DBTest", back_populates="project", cascade="all, delete-orphan")
    memory_entries = relationship("DBMemoryEntry", back_populates="project", cascade="all, delete-orphan")


class DBTest(Base):
    """Test database model"""
    __tablename__ = "tests"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    idea = Column(Text, nullable=False)
    idea_type = Column(Enum(IdeaType), default=IdeaType.CUSTOM)
    parameters = Column(JSON, default={})
    metrics = Column(JSON, default={})
    status = Column(Enum(TestStatus), default=TestStatus.PENDING)
    failure_reason = Column(Enum(FailureReason), nullable=True)
    failure_details = Column(Text, nullable=True)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    execution_time = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    project = relationship("DBProject", back_populates="tests")
    memory_entry = relationship("DBMemoryEntry", back_populates="test", uselist=False)


class DBMemoryEntry(Base):
    """Memory entry database model"""
    __tablename__ = "memory_entries"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    test_id = Column(String(36), ForeignKey("tests.id", ondelete="SET NULL"), nullable=True)
    idea = Column(Text, nullable=False)
    idea_type = Column(Enum(IdeaType), default=IdeaType.CUSTOM)
    parameters = Column(JSON, default={})
    status = Column(Enum(TestStatus), default=TestStatus.PENDING)
    failure_reason = Column(Enum(FailureReason), nullable=True)
    failure_details = Column(Text, nullable=True)
    metrics = Column(JSON, default={})
    entry_metadata = Column(JSON, default={})
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    project = relationship("DBProject", back_populates="memory_entries")
    test = relationship("DBTest", back_populates="memory_entry")


class DatabaseManager:
    """Manages database connections and operations"""
    
    def __init__(self, database_url: str = "sqlite:///./data/brainstormer.db"):
        self.database_url = database_url
        self.engine = None
        self.SessionLocal = None
        self.session_factory = None
        
    def init_db(self):
        """Initialize database connection"""
        # Ensure data directory exists
        db_path = self.database_url.replace("sqlite:///", "")
        if db_path.startswith("./"):
            db_path = db_path[2:]
        os.makedirs(os.path.dirname(db_path), exist_ok=True) if os.path.dirname(db_path) else None
        
        self.engine = create_engine(self.database_url, echo=False)
        self.SessionLocal = scoped_session(sessionmaker(autocommit=False, autoflush=False, bind=self.engine))
        self.session_factory = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        
    def create_tables(self):
        """Create all database tables"""
        Base.metadata.create_all(bind=self.engine)
        
    def get_session(self):
        """Get a new database session"""
        if self.SessionLocal:
            return self.SessionLocal()
        return self.session_factory()
        
    @asynccontextmanager
    async def get_async_session(self):
        """Async context manager for database sessions"""
        session = self.get_session()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()
    
    def close(self):
        """Close database connection"""
        if self.engine:
            self.engine.dispose()
        if self.SessionLocal:
            self.SessionLocal.remove()


# Global database manager instance
DB_MANAGER = None


def get_db_manager(database_url: Optional[str] = None):
    """Get or create the global database manager"""
    global DB_MANAGER
    if DB_MANAGER is None:
        DB_MANAGER = DatabaseManager(database_url or os.getenv("DATABASE_URL", "sqlite:///./data/brainstormer.db"))
        DB_MANAGER.init_db()
        DB_MANAGER.create_tables()
    return DB_MANAGER


def reset_db_manager():
    """Reset the global database manager (for testing)"""
    global DB_MANAGER
    if DB_MANAGER:
        DB_MANAGER.close()
        DB_MANAGER = None


def get_db():
    """Dependency for FastAPI to get database session"""
    db_manager = get_db_manager()
    session = db_manager.get_session()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
