"""
Memory Service for BrainStormer OS
Manages persistent memory of tests and ideas to prevent repetition
"""

import os
import json
import uuid
from datetime import datetime
from typing import Optional, List, Dict, Any
from contextlib import asynccontextmanager

from sqlalchemy import desc, or_, and_
from sqlalchemy.orm import Session

from backend.database import get_db_manager, DBTest, DBMemoryEntry, DBProject
from backend.models import TestStatus, IdeaType, FailureReason, MemoryEntry


class MemoryService:
    """Manages the persistent memory of tests and ideas"""
    
    def __init__(self):
        self.db_manager = get_db_manager()
        
    def _get_session(self) -> Session:
        """Get a database session"""
        return self.db_manager.get_session()
    
    @asynccontextmanager
    async def _get_async_session(self):
        """Async context manager for database sessions"""
        async with self.db_manager.get_async_session() as session:
            yield session
    
    def check_idea_exists(
        self,
        project_id: str,
        idea: str,
        parameters: Optional[Dict[str, Any]] = None,
        idea_type: IdeaType = IdeaType.CUSTOM
    ) -> bool:
        """Check if an idea has already been tested"""
        session = self._get_session()
        try:
            # Normalize the idea for comparison
            idea_hash = self._normalize_idea(idea, parameters)
            
            # Check in memory entries
            query = session.query(DBMemoryEntry).filter(
                DBMemoryEntry.project_id == project_id,
                DBMemoryEntry.idea == idea
            )
            
            if parameters:
                # Also check for similar parameter configurations
                query = query.or_(
                    session.query(DBMemoryEntry).filter(
                        DBMemoryEntry.project_id == project_id,
                        DBMemoryEntry.idea.like(f"%{idea}%"),
                        DBMemoryEntry.parameters == parameters
                    )
                )
            
            existing = query.first()
            return existing is not None
            
        finally:
            session.close()
    
    def _normalize_idea(self, idea: str, parameters: Dict[str, Any] = None) -> str:
        """Normalize idea for comparison"""
        # Basic normalization
        normalized = idea.lower().strip()
        
        # Remove common variations
        normalized = normalized.replace("é", "e").replace("è", "e").replace("à", "a")
        
        # If parameters exist, include them in normalization
        if parameters:
            param_str = json.dumps(parameters, sort_keys=True)
            normalized += f"|{param_str}"
        
        return normalized
    
    def record_test(
        self,
        project_id: str,
        test_id: str,
        idea: str,
        idea_type: IdeaType = IdeaType.CUSTOM,
        parameters: Optional[Dict[str, Any]] = None,
        status: TestStatus = TestStatus.PENDING,
        metrics: Optional[Dict[str, Any]] = None,
        failure_reason: Optional[FailureReason] = None,
        failure_details: Optional[str] = None,
        entry_metadata: Optional[Dict[str, Any]] = None
    ) -> MemoryEntry:
        """Record a test in memory"""
        session = self._get_session()
        try:
            # Create memory entry
            entry = DBMemoryEntry(
                id=str(uuid.uuid4()),
                project_id=project_id,
                test_id=test_id,
                idea=idea,
                idea_type=idea_type,
                parameters=parameters or {},
                status=status,
                failure_reason=failure_reason,
                failure_details=failure_details,
                metrics=metrics or {},
                entry_metadata=metadata or {},
                created_at=datetime.now()
            )
            
            session.add(entry)
            session.commit()
            
            return MemoryEntry(
                id=entry.id,
                project_id=entry.project_id,
                idea=entry.idea,
                idea_type=entry.idea_type,
                parameters=entry.parameters,
                test_id=entry.test_id,
                status=entry.status,
                failure_reason=entry.failure_reason,
                failure_details=entry.failure_details,
                metrics=entry.metrics,
                created_at=entry.created_at,
                entry_metadata=entry.entry_metadata
            )
            
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()
    
    def get_memory(
        self,
        project_id: str,
        filter_status: Optional[TestStatus] = None,
        filter_idea_type: Optional[IdeaType] = None,
        search: str = "",
        limit: int = 100,
        offset: int = 0
    ) -> List[MemoryEntry]:
        """Get memory entries for a project"""
        session = self._get_session()
        try:
            query = session.query(DBMemoryEntry).filter(
                DBMemoryEntry.project_id == project_id
            )
            
            # Apply filters
            if filter_status:
                query = query.filter(DBMemoryEntry.status == filter_status)
            
            if filter_idea_type:
                query = query.filter(DBMemoryEntry.idea_type == filter_idea_type)
            
            if search:
                query = query.filter(
                    or_(
                        DBMemoryEntry.idea.ilike(f"%{search}%"),
                        DBMemoryEntry.failure_details.ilike(f"%{search}%")
                    )
                )
            
            query = query.order_by(desc(DBMemoryEntry.created_at))
            query = query.limit(limit).offset(offset)
            
            entries = query.all()
            
            return [
                MemoryEntry(
                    id=e.id,
                    project_id=e.project_id,
                    idea=e.idea,
                    idea_type=e.idea_type,
                    parameters=e.parameters,
                    test_id=e.test_id,
                    status=e.status,
                    failure_reason=e.failure_reason,
                    failure_details=e.failure_details,
                    metrics=e.metrics,
                    created_at=e.created_at,
                    entry_metadata=e.entry_metadata
                )
                for e in entries
            ]
            
        finally:
            session.close()
    
    def get_memory_statistics(self, project_id: str) -> Dict[str, Any]:
        """Get statistics about memory entries for a project"""
        session = self._get_session()
        try:
            query = session.query(DBMemoryEntry).filter(
                DBMemoryEntry.project_id == project_id
            )
            
            total = query.count()
            
            # Count by status
            status_counts = {}
            for status in TestStatus:
                count = query.filter(DBMemoryEntry.status == status).count()
                if count > 0:
                    status_counts[status.value] = count
            
            # Count by idea type
            type_counts = {}
            for idea_type in IdeaType:
                count = query.filter(DBMemoryEntry.idea_type == idea_type).count()
                if count > 0:
                    type_counts[idea_type.value] = count
            
            # Count by failure reason
            failure_counts = {}
            for reason in FailureReason:
                count = query.filter(DBMemoryEntry.failure_reason == reason).count()
                if count > 0:
                    failure_counts[reason.value] = count
            
            # Get most recent
            recent = query.order_by(desc(DBMemoryEntry.created_at)).limit(5).all()
            
            return {
                "total": total,
                "by_status": status_counts,
                "by_type": type_counts,
                "by_failure_reason": failure_counts,
                "recent": [
                    {
                        "idea": e.idea,
                        "status": e.status.value,
                        "created_at": e.created_at.isoformat()
                    }
                    for e in recent
                ]
            }
            
        finally:
            session.close()
    
    def get_idea_history(
        self,
        project_id: str,
        idea: str
    ) -> List[MemoryEntry]:
        """Get all memory entries for a specific idea"""
        session = self._get_session()
        try:
            query = session.query(DBMemoryEntry).filter(
                DBMemoryEntry.project_id == project_id,
                or_(
                    DBMemoryEntry.idea == idea,
                    DBMemoryEntry.idea.like(f"%{idea}%")
                )
            )
            
            entries = query.order_by(desc(DBMemoryEntry.created_at)).all()
            
            return [
                MemoryEntry(
                    id=e.id,
                    project_id=e.project_id,
                    idea=e.idea,
                    idea_type=e.idea_type,
                    parameters=e.parameters,
                    test_id=e.test_id,
                    status=e.status,
                    failure_reason=e.failure_reason,
                    failure_details=e.failure_details,
                    metrics=e.metrics,
                    created_at=e.created_at,
                    entry_metadata=e.entry_metadata
                )
                for e in entries
            ]
            
        finally:
            session.close()
    
    def clear_memory(self, project_id: str) -> int:
        """Clear all memory entries for a project"""
        session = self._get_session()
        try:
            query = session.query(DBMemoryEntry).filter(
                DBMemoryEntry.project_id == project_id
            )
            
            count = query.count()
            query.delete()
            session.commit()
            
            return count
            
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()
    
    def export_memory(
        self,
        project_id: str,
        format: str = "json"
    ) -> str:
        """Export memory entries for a project"""
        entries = self.get_memory(project_id, limit=10000)
        
        if format == "json":
            return json.dumps(
                [e.model_dump() for e in entries],
                indent=2,
                default=str,
                ensure_ascii=False
            )
        elif format == "markdown":
            md = "# BrainStormer OS - Mémoire du Projet\n\n"
            md += f"**Projet ID:** {project_id}\n\n"
            md += "## Statistiques\n\n"
            stats = self.get_memory_statistics(project_id)
            md += f"- **Total:** {stats['total']} entrées\n"
            md += "\n## Historique\n\n"
            
            for entry in entries:
                status_emoji = {
                    "success": "✅",
                    "failure": "❌",
                    "rejected": "⚠️",
                    "pending": "⏳"
                }.get(entry.status.value, "❓")
                
                md += f"### {status_emoji} {entry.idea}\n\n"
                md += f"- **Type:** {entry.idea_type.value}\n"
                md += f"- **Statut:** {entry.status.value}\n"
                if entry.failure_reason:
                    md += f"- **Raison:** {entry.failure_reason.value}\n"
                if entry.failure_details:
                    md += f"- **Détails:** {entry.failure_details}\n"
                if entry.metrics:
                    md += f"- **Métriques:** {json.dumps(entry.metrics, ensure_ascii=False)}\n"
                md += f"- **Date:** {entry.created_at}\n\n"
            
            return md
        
        return ""
    
    def import_memory(
        self,
        project_id: str,
        data: str,
        format: str = "json"
    ) -> int:
        """Import memory entries for a project"""
        session = self._get_session()
        try:
            if format == "json":
                entries = json.loads(data)
            else:
                raise ValueError(f"Format {format} not supported for import")
            
            count = 0
            for entry_data in entries:
                entry = DBMemoryEntry(
                    id=entry_data.get("id", str(uuid.uuid4())),
                    project_id=project_id,
                    test_id=entry_data.get("test_id"),
                    idea=entry_data.get("idea", ""),
                    idea_type=entry_data.get("idea_type", IdeaType.CUSTOM),
                    parameters=entry_data.get("parameters", {}),
                    status=entry_data.get("status", TestStatus.PENDING),
                    failure_reason=entry_data.get("failure_reason"),
                    failure_details=entry_data.get("failure_details"),
                    metrics=entry_data.get("metrics", {}),
                    entry_metadata=entry_data.get("entry_metadata") or entry_data.get("metadata", {}),
                    created_at=datetime.fromisoformat(entry_data.get("created_at"))
                    if entry_data.get("created_at") else datetime.now()
                )
                session.add(entry)
                count += 1
            
            session.commit()
            return count
            
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()


# Global memory service instance
MEMORY = None


def get_memory_service():
    """Get or create the global memory service"""
    global MEMORY
    if MEMORY is None:
        MEMORY = MemoryService()
    return MEMORY


def reset_memory_service():
    """Reset the global memory service"""
    global MEMORY
    MEMORY = None


if __name__ == "__main__":
    # Test the memory service
    service = get_memory_service()
    
    # Test recording
    entry = service.record_test(
        project_id="test_project",
        test_id="test_001",
        idea="TDP 8W",
        idea_type=IdeaType.AXIS,
        parameters={"tdp": 8},
        status=TestStatus.SUCCESS,
        metrics={"fps": 45.5, "autonomie": "4h00"},
        entry_metadata={"test_tool": "MangoHud"}
    )
    
    print(f"Recorded entry: {entry.id}")
    
    # Test check
    exists = service.check_idea_exists("test_project", "TDP 8W")
    print(f"Idea exists: {exists}")
    
    # Test statistics
    stats = service.get_memory_statistics("test_project")
    print(f"Statistics: {stats}")
    
    # Test export
    md = service.export_memory("test_project", format="markdown")
    print(f"\nMarkdown export:\n{md}")
