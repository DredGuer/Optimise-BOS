"""Tests for database operations"""

import pytest
import os
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.database import DatabaseManager, get_db_manager, reset_db_manager, DBProject, DBTest, DBMemoryEntry
from backend.models import ProjectStatus, TestStatus, IdeaType, FailureReason


@pytest.fixture(scope="function")
def db_manager():
    """Create a fresh database manager for each test"""
    # Use in-memory SQLite for testing
    test_db_url = "sqlite:///:memory:"
    manager = DatabaseManager(test_db_url)
    manager.init_db()
    manager.create_tables()
    yield manager
    manager.close()


@pytest.fixture(scope="function")
def session(db_manager):
    """Create a fresh session for each test"""
    session = db_manager.get_session()
    yield session
    session.close()


class TestDatabaseModels:
    """Test database model operations"""
    
    def test_create_project(self, session):
        """Test creating a project"""
        project = DBProject(
            title="Test Project",
            description="Test Description",
            constraints=["30 FPS minimum"],
            objectives=["Maximiser l'autonomie"],
            axes=["TDP", "Résolution"],
            wildcards=["Mode avion"],
            test_tools=["MangoHud"],
            status=ProjectStatus.PENDING
        )
        
        session.add(project)
        session.commit()
        
        # Verify
        fetched = session.query(DBProject).filter(DBProject.title == "Test Project").first()
        assert fetched is not None
        assert fetched.title == "Test Project"
        assert fetched.description == "Test Description"
        assert fetched.constraints == ["30 FPS minimum"]
        assert fetched.objectives == ["Maximiser l'autonomie"]
        assert fetched.status == ProjectStatus.PENDING
    
    def test_create_test(self, session):
        """Test creating a test"""
        project = DBProject(
            title="Test Project",
            status=ProjectStatus.PENDING
        )
        session.add(project)
        session.commit()
        
        test = DBTest(
            project_id=project.id,
            idea="TDP 8W",
            idea_type=IdeaType.AXIS,
            parameters={"tdp": 8},
            metrics={"fps": 45.5},
            status=TestStatus.SUCCESS,
            failure_reason=None
        )
        
        session.add(test)
        session.commit()
        
        # Verify
        fetched = session.query(DBTest).filter(DBTest.idea == "TDP 8W").first()
        assert fetched is not None
        assert fetched.idea == "TDP 8W"
        assert fetched.idea_type == IdeaType.AXIS
        assert fetched.parameters == {"tdp": 8}
        assert fetched.status == TestStatus.SUCCESS
    
    def test_create_memory_entry(self, session):
        """Test creating a memory entry"""
        project = DBProject(
            title="Test Project",
            status=ProjectStatus.PENDING
        )
        session.add(project)
        session.commit()
        
        test = DBTest(
            project_id=project.id,
            idea="Test Idea",
            status=TestStatus.SUCCESS
        )
        session.add(test)
        session.commit()
        
        memory = DBMemoryEntry(
            project_id=project.id,
            test_id=test.id,
            idea="Test Idea",
            idea_type=IdeaType.AXIS,
            status=TestStatus.SUCCESS,
            metrics={"fps": 45.5}
        )
        
        session.add(memory)
        session.commit()
        
        # Verify
        fetched = session.query(DBMemoryEntry).filter(DBMemoryEntry.idea == "Test Idea").first()
        assert fetched is not None
        assert fetched.idea == "Test Idea"
        assert fetched.status == TestStatus.SUCCESS
        assert fetched.test_id == test.id
    
    def test_project_test_relationship(self, session):
        """Test relationship between project and tests"""
        project = DBProject(
            title="Test Project",
            status=ProjectStatus.PENDING
        )
        session.add(project)
        session.commit()
        
        test1 = DBTest(project_id=project.id, idea="Test 1", status=TestStatus.SUCCESS)
        test2 = DBTest(project_id=project.id, idea="Test 2", status=TestStatus.FAILURE)
        
        session.add(test1)
        session.add(test2)
        session.commit()
        
        # Verify relationship
        fetched_project = session.query(DBProject).filter(DBProject.id == project.id).first()
        assert len(fetched_project.tests) == 2
        
        test_titles = [t.idea for t in fetched_project.tests]
        assert "Test 1" in test_titles
        assert "Test 2" in test_titles


class TestDatabaseManager:
    """Test database manager operations"""
    
    def test_init_db(self, db_manager):
        """Test database initialization"""
        assert db_manager.engine is not None
        assert db_manager.SessionLocal is not None
    
    def test_create_tables(self, db_manager):
        """Test table creation"""
        session = db_manager.get_session()
        
        # Try to query a table
        from sqlalchemy import text
        result = session.execute(text("SELECT name FROM sqlite_master WHERE type='table'"))
        tables = [row[0] for row in result.fetchall()]
        
        assert "projects" in tables
        assert "tests" in tables
        assert "memory_entries" in tables
        
        session.close()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
