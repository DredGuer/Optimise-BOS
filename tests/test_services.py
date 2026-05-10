"""Tests for service layer"""

import pytest
import os
import sys
from pathlib import Path
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.models import (
    ProjectCreate, TestStatus, IdeaType, FailureReason, 
    FilterValidation, SolutionRanking, TestMetrics
)
from backend.services.logic_filter import LogicFilter, get_filter, reset_filter
from backend.services.memory_service import MemoryService, get_memory_service, reset_memory_service


@pytest.fixture(scope="function")
def filter_service():
    """Create a fresh filter service for each test"""
    reset_filter()
    filter = get_filter(use_llm=False)
    yield filter
    reset_filter()


@pytest.fixture(scope="function")
def memory_service():
    """Create a fresh memory service for each test"""
    reset_memory_service()
    memory = get_memory_service()
    yield memory
    reset_memory_service()


class TestLogicFilter:
    """Test the logic filter service"""
    
    def test_absurd_idea_filter(self, filter_service):
        """Test filtering absurd ideas"""
        result = filter_service.filter_idea(
            idea="Jouer écran éteint",
            constraints=[],
            objectives=[],
            use_llm=False
        )
        
        assert not result.is_valid
        assert result.failure_reason == FailureReason.LOGIC
    
    def test_no_power_filter(self, filter_service):
        """Test filtering no power ideas"""
        result = filter_service.filter_idea(
            idea="Déconnecter la batterie",
            constraints=[],
            objectives=[],
            use_llm=False
        )
        
        assert not result.is_valid
        assert result.failure_reason == FailureReason.LOGIC
    
    def test_valid_idea(self, filter_service):
        """Test valid idea passes filter"""
        result = filter_service.filter_idea(
            idea="TDP 8W",
            constraints=["30 FPS minimum"],
            objectives=["Maximiser l'autonomie"],
            use_llm=False
        )
        
        assert result.is_valid
        assert result.reason == "Idée valide - passe tous les filtres"
    
    def test_constraint_violation(self, filter_service):
        """Test constraint violation detection"""
        result = filter_service.filter_idea(
            idea="15 FPS",
            constraints=["30 FPS minimum"],
            objectives=[],
            use_llm=False
        )
        
        assert not result.is_valid
        assert result.failure_reason == FailureReason.CONSTRAINT
    
    def test_wifi_constraint(self, filter_service):
        """Test Wi-Fi constraint violation"""
        result = filter_service.filter_idea(
            idea="Mode avion",
            constraints=["Wi-Fi obligatoire"],
            objectives=[],
            use_llm=False
        )
        
        assert not result.is_valid
        assert result.failure_reason == FailureReason.CONSTRAINT
    
    def test_filter_multiple_ideas(self, filter_service):
        """Test filtering multiple ideas"""
        ideas = [
            "Jouer écran éteint",
            "TDP 8W",
            "Mode avion",
            "Résolution 1280x800"
        ]
        
        result = filter_service.filter_ideas(
            ideas=ideas,
            constraints=["30 FPS minimum", "Wi-Fi obligatoire"],
            objectives=["Maximiser l'autonomie"],
            use_llm=False
        )
        
        assert result["statistics"]["total"] == 4
        assert result["statistics"]["rejected"] >= 1
        assert result["statistics"]["valid"] >= 1


class TestMemoryService:
    """Test the memory service"""
    
    def test_record_and_retrieve(self, memory_service):
        """Test recording and retrieving memory entries"""
        entry = memory_service.record_test(
            project_id="test_project",
            test_id="test_001",
            idea="TDP 8W",
            idea_type=IdeaType.AXIS,
            parameters={"tdp": 8},
            status=TestStatus.SUCCESS,
            metrics={"fps": 45.5, "autonomie": "4h00"}
        )
        
        assert entry is not None
        assert entry.idea == "TDP 8W"
        assert entry.status == TestStatus.SUCCESS
        
        # Retrieve
        entries = memory_service.get_memory("test_project")
        assert len(entries) == 1
        assert entries[0].idea == "TDP 8W"
    
    def test_check_idea_exists(self, memory_service):
        """Test checking if idea exists in memory"""
        # Record an idea
        memory_service.record_test(
            project_id="test_project",
            test_id="test_001",
            idea="TDP 8W",
            status=TestStatus.SUCCESS
        )
        
        # Check existence
        exists = memory_service.check_idea_exists("test_project", "TDP 8W")
        assert exists is True
        
        # Check non-existence
        exists = memory_service.check_idea_exists("test_project", "New Idea")
        assert exists is False
    
    def test_memory_statistics(self, memory_service):
        """Test memory statistics"""
        # Record some entries
        memory_service.record_test(
            project_id="test_project",
            test_id="test_001",
            idea="Idea 1",
            status=TestStatus.SUCCESS
        )
        memory_service.record_test(
            project_id="test_project",
            test_id="test_002",
            idea="Idea 2",
            status=TestStatus.FAILURE
        )
        memory_service.record_test(
            project_id="test_project",
            test_id="test_003",
            idea="Idea 3",
            status=TestStatus.REJECTED
        )
        
        stats = memory_service.get_memory_statistics("test_project")
        assert stats["total"] == 3
        assert stats["by_status"]["success"] == 1
        assert stats["by_status"]["failure"] == 1
        assert stats["by_status"]["rejected"] == 1
    
    def test_export_markdown(self, memory_service):
        """Test exporting memory to markdown"""
        memory_service.record_test(
            project_id="test_project",
            test_id="test_001",
            idea="TDP 8W",
            status=TestStatus.SUCCESS,
            metrics={"fps": 45.5}
        )
        
        md = memory_service.export_memory("test_project", format="markdown")
        
        assert "# BrainStormer OS - Mémoire du Projet" in md
        assert "TDP 8W" in md
        assert "Succès" in md


class TestProjectService:
    """Test the project service (mocked)"""
    
    def test_project_creation(self):
        """Test project creation"""
        from backend.services.project_service import ProjectService, get_project_service, reset_project_service
        
        reset_project_service()
        service = get_project_service()
        
        project_data = ProjectCreate(
            title="Test Project",
            description="Test Description",
            constraints=["30 FPS minimum"],
            objectives=["Maximiser l'autonomie"],
            axes=["TDP", "Résolution"],
            wildcards=["Mode avion"],
            test_tools=["MangoHud"]
        )
        
        project = service.create_project(project_data)
        
        assert project is not None
        assert project.title == "Test Project"
        assert project.description == "Test Description"
        assert project.status == "pending"
        
        # Clean up
        reset_project_service()
    
    def test_project_deletion(self):
        """Test project deletion"""
        from backend.services.project_service import get_project_service, reset_project_service
        
        reset_project_service()
        service = get_project_service()
        
        project_data = ProjectCreate(
            title="Test Project to Delete",
            description="Will be deleted",
            constraints=[],
            objectives=[],
            axes=[],
            wildcards=[],
            test_tools=[]
        )
        
        project = service.create_project(project_data)
        project_id = project.id
        
        # Delete
        success = service.delete_project(project_id)
        assert success is True
        
        # Verify deletion
        deleted = service.get_project(project_id)
        assert deleted is None
        
        # Clean up
        reset_project_service()
    
    def test_export_to_markdown(self):
        """Test exporting project to markdown"""
        from backend.services.project_service import get_project_service, reset_project_service
        
        reset_project_service()
        service = get_project_service()
        
        project_data = ProjectCreate(
            title="Test Project for Export",
            description="Test Description",
            constraints=["30 FPS minimum"],
            objectives=["Maximiser l'autonomie"],
            axes=["TDP"],
            wildcards=["Mode avion"],
            test_tools=[]
        )
        
        project = service.create_project(project_data)
        
        md = service.export_to_markdown(project.id)
        
        assert "# Test Project for Export" in md
        assert "Test Description" in md
        assert "30 FPS minimum" in md
        
        # Clean up
        service.delete_project(project.id)
        reset_project_service()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
