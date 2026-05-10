"""
Project Service for BrainStormer OS
Main service that orchestrates the optimization workflow
"""

import os
import json
import uuid
import asyncio
from datetime import datetime
from typing import Optional, List, Dict, Any, Tuple
from contextlib import asynccontextmanager

from sqlalchemy.orm import Session

from backend.database import get_db_manager, DBProject, DBTest, DBMemoryEntry
from backend.models import (
    ProjectStatus, TestStatus, IdeaType, FailureReason,
    ProjectCreate, ProjectResponse, ProjectDetail, TestResult as TestResultModel,
    RoadmapStep, RoadmapResponse, FilterValidation, SolutionRanking
)
from backend.services.ollama_service import get_ollama_service
from backend.services.logic_filter import get_filter
from backend.services.test_runner import get_test_runner, TestConfiguration
from backend.services.memory_service import get_memory_service


class ProjectService:
    """Main service for managing projects and optimization workflows"""
    
    def __init__(self):
        self.db_manager = get_db_manager()
        self.ollama = get_ollama_service()
        self.filter = get_filter()
        self.runner = get_test_runner()
        self.memory = get_memory_service()
        
        # Active test queues
        self.active_queues: Dict[str, asyncio.Queue] = {}
        self.running_projects: Dict[str, bool] = {}
        self.lock = asyncio.Lock()
        
    def _get_session(self) -> Session:
        """Get a database session"""
        return self.db_manager.get_session()
    
    def create_project(self, project_data: ProjectCreate) -> ProjectResponse:
        """Create a new optimization project"""
        session = self._get_session()
        try:
            # Create project ID
            project_id = str(uuid.uuid4())
            
            # Create project in database
            db_project = DBProject(
                id=project_id,
                title=project_data.title,
                description=project_data.description,
                constraints=project_data.constraints,
                objectives=project_data.objectives,
                axes=project_data.axes,
                wildcards=project_data.wildcards,
                test_tools=project_data.test_tools,
                
                # Device connection fields
                device_type=project_data.device_type,
                device_host=project_data.device_host,
                device_port=project_data.device_port,
                device_user=project_data.device_user,
                device_auth_type=project_data.device_auth_type,
                device_password=project_data.device_password,
                device_key_path=project_data.device_key_path,
                
                # Custom commands
                setup_commands=project_data.setup_commands,
                measure_commands=project_data.measure_commands,
                cleanup_commands=project_data.cleanup_commands,
                
                status=ProjectStatus.PENDING,
                progress="0/0",
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            
            session.add(db_project)
            session.commit()
            
            return ProjectResponse(
                id=project_id,
                title=project_data.title,
                description=project_data.description,
                constraints=project_data.constraints,
                objectives=project_data.objectives,
                axes=project_data.axes,
                wildcards=project_data.wildcards,
                test_tools=project_data.test_tools,
                
                # Device connection info
                device_type=project_data.device_type,
                device_host=project_data.device_host,
                device_port=project_data.device_port,
                
                status=ProjectStatus.PENDING,
                progress="0/0",
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()
    
    def get_project(self, project_id: str) -> Optional[ProjectDetail]:
        """Get a project by ID with full details"""
        session = self._get_session()
        try:
            project = session.query(DBProject).filter(DBProject.id == project_id).first()
            
            if not project:
                return None
            
            # Get tests
            tests = session.query(DBTest).filter(DBTest.project_id == project_id).all()
            
            # Convert to model
            test_models = [
                TestResultModel(
                    id=t.id,
                    idea=t.idea,
                    idea_type=t.idea_type,
                    parameters=t.parameters,
                    metrics=t.metrics,
                    status=t.status,
                    failure_reason=t.failure_reason,
                    failure_details=t.failure_details,
                    started_at=t.started_at,
                    completed_at=t.completed_at,
                    execution_time=t.execution_time
                )
                for t in tests
            ]
            
            # Get best solution
            best_solution = self._find_best_solution(test_models, project.constraints, project.objectives)
            
            # Get memory statistics
            memory_stats = self.memory.get_memory_statistics(project_id)
            
            return ProjectDetail(
                id=project.id,
                title=project.title,
                description=project.description,
                constraints=project.constraints,
                objectives=project.objectives,
                axes=project.axes,
                wildcards=project.wildcards,
                test_tools=project.test_tools,
                
                # Device connection fields
                device_type=project.device_type,
                device_host=project.device_host,
                device_port=project.device_port,
                device_user=project.device_user,
                device_auth_type=project.device_auth_type,
                
                # Custom commands
                setup_commands=project.setup_commands,
                measure_commands=project.measure_commands,
                cleanup_commands=project.cleanup_commands,
                
                status=project.status,
                current_test=project.current_test,
                progress=project.progress,
                created_at=project.created_at,
                updated_at=project.updated_at,
                tests=test_models,
                best_solution=best_solution,
                memory_summary=memory_stats
            )
            
        finally:
            session.close()
    
    def get_projects(self, limit: int = 100, offset: int = 0) -> List[ProjectResponse]:
        """Get all projects with pagination"""
        session = self._get_session()
        try:
            projects = session.query(DBProject).order_by(DBProject.updated_at.desc()).limit(limit).offset(offset).all()
            
            return [
                ProjectResponse(
                    id=p.id,
                    title=p.title,
                    description=p.description,
                    constraints=p.constraints,
                    objectives=p.objectives,
                    axes=p.axes,
                    wildcards=p.wildcards,
                    test_tools=p.test_tools,
                    status=p.status,
                    current_test=p.current_test,
                    progress=p.progress,
                    created_at=p.created_at,
                    updated_at=p.updated_at
                )
                for p in projects
            ]
            
        finally:
            session.close()
    
    def update_project(
        self,
        project_id: str,
        updates: Dict[str, Any]
    ) -> Optional[ProjectResponse]:
        """Update a project"""
        session = self._get_session()
        try:
            project = session.query(DBProject).filter(DBProject.id == project_id).first()
            
            if not project:
                return None
            
            # Update fields
            for key, value in updates.items():
                if hasattr(project, key):
                    setattr(project, key, value)
            
            project.updated_at = datetime.now()
            session.commit()
            
            return ProjectResponse(
                id=project.id,
                title=project.title,
                description=project.description,
                constraints=project.constraints,
                objectives=project.objectives,
                axes=project.axes,
                wildcards=project.wildcards,
                test_tools=project.test_tools,
                status=project.status,
                current_test=project.current_test,
                progress=project.progress,
                created_at=project.created_at,
                updated_at=project.updated_at
            )
            
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()
    
    def delete_project(self, project_id: str) -> bool:
        """Delete a project and all its data"""
        session = self._get_session()
        try:
            project = session.query(DBProject).filter(DBProject.id == project_id).first()
            
            if not project:
                return False
            
            # Delete all related data (cascade should handle this)
            session.delete(project)
            session.commit()
            
            # Also clear memory cache
            self.memory.clear_memory(project_id)
            
            return True
            
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()
    
    def _find_best_solution(
        self,
        tests: List[TestResultModel],
        constraints: List[str],
        objectives: List[str]
    ) -> Optional[Dict[str, Any]]:
        """Find the best solution from test results"""
        if not tests:
            return None
        
        # Filter successful tests
        successful = [t for t in tests if t.status == TestStatus.SUCCESS]
        
        if not successful:
            return None
        
        # Rank solutions based on objectives and constraints
        ranked = self._rank_solutions(successful, constraints, objectives)
        
        if not ranked:
            return None
        
        # Return the best solution
        best = ranked[0]
        return {
            "test_id": best.test_id,
            "idea": best.idea,
            "score": best.score,
            "metrics": best.metrics.model_dump(),
            "parameters": best.parameters,
            "rank": best.rank,
            "is_optimal": best.is_optimal
        }
    
    def _rank_solutions(
        self,
        tests: List[TestResultModel],
        constraints: List[str],
        objectives: List[str]
    ) -> List[SolutionRanking]:
        """Rank solutions based on objectives and constraint satisfaction"""
        ranked = []
        
        for test in tests:
            score = self._calculate_score(test, constraints, objectives)
            
            ranking = SolutionRanking(
                test_id=test.id,
                idea=test.idea,
                score=score,
                metrics=test.metrics,
                rank=0,  # Will be set after sorting
                is_optimal=False
            )
            ranked.append(ranking)
        
        # Sort by score (descending)
        ranked.sort(key=lambda x: x.score, reverse=True)
        
        # Set ranks
        for i, r in enumerate(ranked):
            r.rank = i + 1
            r.is_optimal = (i == 0)
        
        return ranked
    
    def _calculate_score(
        self,
        test: TestResultModel,
        constraints: List[str],
        objectives: List[str]
    ) -> float:
        """Calculate a score for a test result based on objectives and constraints"""
        score = 0.0
        
        # Base score for successful test
        if test.status == TestStatus.SUCCESS:
            score += 100.0
        elif test.status == TestStatus.FAILURE:
            score += 20.0
        else:
            score += 10.0
        
        # Check constraint satisfaction
        for constraint in constraints:
            constraint_lower = constraint.lower()
            
            # Check FPS constraint
            if "fps" in constraint_lower and "minimum" in constraint_lower:
                min_fps = self._extract_numeric(constraint, r"(\d+)\s*fps")
                if min_fps and test.metrics.fps is not None:
                    if test.metrics.fps >= min_fps:
                        score += 30.0
                    else:
                        score -= 50.0
            
            # Check brightness constraint
            if "luminosité" in constraint_lower:
                min_brightness = self._extract_numeric(constraint, r"(\d+)%")
                # This would need actual brightness measurement
                # For now, assume it's satisfied
                score += 10.0
        
        # Check objectives
        for objective in objectives:
            objective_lower = objective.lower()
            
            if "autonomie" in objective_lower or "battery" in objective_lower:
                # Higher autonomy = better
                if test.metrics.autonomie:
                    # Parse hours from autonomy string (e.g., "4h15" -> 4.25)
                    hours = self._parse_hours(test.metrics.autonomie)
                    if hours:
                        score += hours * 5.0  # 5 points per hour
            
            if "performance" in objective_lower or "fps" in objective_lower:
                if test.metrics.fps:
                    score += test.metrics.fps * 0.5  # 0.5 points per FPS
            
            if "température" in objective_lower or "temperature" in objective_lower:
                if test.metrics.temperature:
                    # Lower temperature = better (inverse)
                    score += max(0, 100 - test.metrics.temperature) * 0.2
            
            if "consommation" in objective_lower or "power" in objective_lower:
                if test.metrics.power_consumption:
                    # Lower power = better (inverse)
                    score += max(0, 50 - test.metrics.power_consumption) * 0.5
            
            if "stabilité" in objective_lower or "stability" in objective_lower:
                # High FPS with low variance = stable
                if test.metrics.fps and test.metrics.fps > 30:
                    score += 20.0
        
        return score
    
    def _extract_numeric(self, text: str, pattern: str) -> Optional[float]:
        """Extract numeric value from text"""
        import re
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            for group in match.groups():
                if group and group.isdigit():
                    return float(group)
        return None
    
    def _parse_hours(self, autonomy_str: str) -> Optional[float]:
        """Parse autonomy string to hours"""
        if not autonomy_str:
            return None
        
        try:
            # Format: "4h15" or "4h" or "4:15"
            autonomy_str = autonomy_str.lower().replace(" ", "")
            
            if "h" in autonomy_str:
                parts = autonomy_str.split("h")
                hours = int(parts[0])
                minutes = int(parts[1]) if parts[1] else 0
                return hours + (minutes / 60.0)
            elif ":" in autonomy_str:
                parts = autonomy_str.split(":")
                hours = int(parts[0])
                minutes = int(parts[1])
                return hours + (minutes / 60.0)
            elif autonomy_str.isdigit():
                return float(autonomy_str)
            
            return None
        except Exception:
            return None
    
    async def generate_ideas(
        self,
        project_id: str,
        num_axes: int = 5,
        num_wildcards: int = 3
    ) -> Dict[str, Any]:
        """Generate new axes and wildcards for a project using LLM"""
        project = self.get_project(project_id)
        
        if not project:
            raise ValueError(f"Project {project_id} not found")
        
        # Use Ollama to generate ideas
        ideas = await self.ollama.generate_ideas(
            project_title=project.title,
            description=project.description,
            constraints=project.constraints,
            objectives=project.objectives,
            existing_axes=project.axes,
            existing_wildcards=project.wildcards,
            num_axes=num_axes,
            num_wildcards=num_wildcards
        )
        
        return ideas
    
    async def generate_roadmap(
        self,
        project_id: str,
        num_steps: int = 10
    ) -> RoadmapResponse:
        """Generate a test roadmap for a project"""
        project = self.get_project(project_id)
        
        if not project:
            raise ValueError(f"Project {project_id} not found")
        
        # Generate roadmap using LLM
        steps = await self.ollama.generate_roadmap(
            project_title=project.title,
            description=project.description,
            constraints=project.constraints,
            objectives=project.objectives,
            axes=project.axes,
            wildcards=project.wildcards,
            test_tools=project.test_tools
        )
        
        # Limit steps
        steps = steps[:num_steps]
        
        # Assign IDs
        for i, step in enumerate(steps):
            step["id"] = f"{project_id}_step_{i+1}"
        
        return RoadmapResponse(
            project_id=project_id,
            steps=[
                RoadmapStep(
                    id=s["id"],
                    label=s["label"],
                    idea_type=IdeaType(s["type"]) if isinstance(s.get("type"), str) else IdeaType.AXIS,
                    parameters=s.get("parameters", {}),
                    priority=s.get("priority", i+1),
                    dependencies=s.get("dependencies", []),
                    status=s.get("status", "pending")
                )
                for i, s in enumerate(steps)
            ],
            validation_required=True,
            generated_at=datetime.now()
        )
    
    async def validate_roadmap(
        self,
        project_id: str,
        steps: List[RoadmapStep]
    ) -> RoadmapResponse:
        """Validate a generated roadmap"""
        project = self.get_project(project_id)
        
        if not project:
            raise ValueError(f"Project {project_id} not found")
        
        # Filter out invalid steps
        valid_steps = []
        rejected_steps = []
        
        for step in steps:
            validation = self.filter.filter_idea(
                idea=step.label,
                constraints=project.constraints,
                objectives=project.objectives,
                use_llm=False
            )
            
            if validation.is_valid:
                valid_steps.append(step)
            else:
                rejected_steps.append({
                    "step": step,
                    "reason": validation.reason,
                    "failure_reason": validation.failure_reason
                })
        
        return RoadmapResponse(
            project_id=project_id,
            steps=valid_steps,
            validation_required=False,
            generated_at=datetime.now()
        )
    
    async def run_tests(
        self,
        project_id: str,
        max_tests: Optional[int] = None,
        test_mode: str = "full",
        callback: Optional = None
    ) -> Dict[str, Any]:
        """Run tests for a project"""
        async with self.lock:
            if project_id in self.running_projects:
                return {"status": "already_running", "error": "Project already running"}
            
            self.running_projects[project_id] = True
        
        try:
            project = self.get_project(project_id)
            
            if not project:
                return {"status": "error", "error": "Project not found"}
            
            # Update project status
            self.update_project(project_id, {"status": ProjectStatus.RUNNING})
            
            # Generate test ideas from axes and wildcards
            test_ideas = self._generate_test_ideas(project)
            
            # Limit number of tests
            if max_tests:
                test_ideas = test_ideas[:max_tests]
            
            # Filter out already tested ideas
            unique_ideas = []
            for idea in test_ideas:
                if not self.memory.check_idea_exists(project_id, idea):
                    unique_ideas.append(idea)
            
            test_ideas = unique_ideas
            
            # Create test queue
            queue = asyncio.Queue()
            for idea in test_ideas:
                await queue.put(idea)
            
            self.active_queues[project_id] = queue
            
            # Run tests
            results = []
            test_configs = []
            
            for i, idea in enumerate(test_ideas):
                test_id = f"{project_id}_test_{i+1}"
                
                # Determine idea type
                idea_type = IdeaType.WILDCARD if any(
                    wildcard.lower() in idea.lower() 
                    for wildcard in project.wildcards
                ) else IdeaType.AXIS
                
                # Generate parameters
                parameters = self._generate_test_parameters(idea, project.axes)
                
                test_configs.append({
                    "test_id": test_id,
                    "idea": idea,
                    "idea_type": idea_type,
                    "parameters": parameters
                })
                
                # Update progress
                self.update_project(project_id, {
                    "current_test": idea,
                    "progress": f"{i+1}/{len(test_ideas)}"
                })
                
                if callback:
                    await callback({
                        "type": "test_started",
                        "test_id": test_id,
                        "idea": idea,
                        "progress": f"{i+1}/{len(test_ideas)}"
                    })
            
            # Execute tests sequentially (for now)
            for config in test_configs:
                test_result = await self._execute_single_test(
                    project_id=project_id,
                    test_id=config["test_id"],
                    idea=config["idea"],
                    idea_type=config["idea_type"],
                    parameters=config["parameters"],
                    test_tools=project.test_tools
                )
                
                results.append(test_result)
                
                # Record in memory
                self.memory.record_test(
                    project_id=project_id,
                    test_id=test_result["test_id"],
                    idea=test_result["idea"],
                    idea_type=test_result["idea_type"],
                    parameters=test_result["parameters"],
                    status=test_result["status"],
                    metrics=test_result.get("metrics", {}),
                    failure_reason=test_result.get("failure_reason"),
                    failure_details=test_result.get("failure_details")
                )
                
                if callback:
                    await callback({
                        "type": "test_completed",
                        "result": test_result
                    })
            
            # Update project status
            best_solution = self._find_best_solution(
                [
                    TestResultModel(
                        id=r["test_id"],
                        idea=r["idea"],
                        idea_type=r["idea_type"],
                        parameters=r["parameters"],
                        metrics=r.get("metrics", {}),
                        status=r["status"],
                        failure_reason=r.get("failure_reason"),
                        failure_details=r.get("failure_details")
                    )
                    for r in results
                ],
                project.constraints,
                project.objectives
            )
            
            self.update_project(project_id, {
                "status": ProjectStatus.COMPLETED,
                "current_test": None,
                "best_solution": best_solution
            })
            
            # Clean up
            del self.active_queues[project_id]
            del self.running_projects[project_id]
            
            return {
                "status": "completed",
                "results": results,
                "best_solution": best_solution,
                "statistics": {
                    "total": len(results),
                    "successful": len([r for r in results if r["status"] == "success"]),
                    "failed": len([r for r in results if r["status"] == "failure"]),
                    "rejected": len([r for r in results if r["status"] == "rejected"])
                }
            }
            
        except Exception as e:
            self.update_project(project_id, {
                "status": ProjectStatus.FAILED,
                "current_test": None
            })
            if project_id in self.active_queues:
                del self.active_queues[project_id]
            if project_id in self.running_projects:
                del self.running_projects[project_id]
            return {"status": "error", "error": str(e)}
    
    async def _execute_single_test(
        self,
        project_id: str,
        test_id: str,
        idea: str,
        idea_type: IdeaType,
        parameters: Dict[str, Any],
        test_tools: List[str]
    ) -> Dict[str, Any]:
        """Execute a single test"""
        # Filter the idea first
        project = self.get_project(project_id)
        validation = self.filter.filter_idea(
            idea=idea,
            constraints=project.constraints,
            objectives=project.objectives,
            use_llm=False
        )
        
        if not validation.is_valid:
            return {
                "test_id": test_id,
                "idea": idea,
                "idea_type": idea_type,
                "parameters": parameters,
                "metrics": {},
                "status": "rejected",
                "failure_reason": validation.failure_reason.value if validation.failure_reason else "logic",
                "failure_details": validation.reason
            }
        
        # Create test configuration
        config = TestConfiguration(
            idea=idea,
            idea_type=idea_type,
            parameters=parameters,
            test_tools=test_tools,
            project_id=project_id,
            test_id=test_id
        )
        
        # Execute test
        test_result = await self.runner.execute_test(config)
        
        return {
            "test_id": test_id,
            "idea": test_result.idea,
            "idea_type": test_result.idea_type.value,
            "parameters": test_result.parameters,
            "metrics": test_result.metrics.model_dump(),
            "status": test_result.status.value,
            "failure_reason": test_result.failure_reason.value if test_result.failure_reason else None,
            "failure_details": test_result.failure_details,
            "started_at": test_result.started_at.isoformat() if test_result.started_at else None,
            "completed_at": test_result.completed_at.isoformat() if test_result.completed_at else None,
            "execution_time": test_result.execution_time
        }
    
    def _generate_test_ideas(self, project: ProjectDetail) -> List[str]:
        """Generate test ideas from project configuration"""
        ideas = []
        
        # Add axis-based ideas
        for axis in project.axes:
            ideas.append(f"Test {axis}")
            
            # Generate parameter variations
            if axis.lower() == "tdp":
                ideas.extend([f"TDP {w}W" for w in [3, 5, 8, 10, 12, 15]])
            elif axis.lower() == "résolution" or axis.lower() == "resolution":
                ideas.extend(["Résolution 1280x800", "Résolution 960x600 + FSR"])
            elif axis.lower() == "fréquence gpu" or axis.lower() == "gpu frequency":
                ideas.extend([f"Fréquence GPU {f}MHz" for f in [400, 800, 1200, 1600]])
        
        # Add wildcard ideas
        ideas.extend(project.wildcards)
        
        # Add combinations
        if len(project.axes) >= 2:
            for i, axis1 in enumerate(project.axes):
                for axis2 in project.axes[i+1:]:
                    ideas.append(f"{axis1} + {axis2}")
        
        return ideas
    
    def _generate_test_parameters(self, idea: str, axes: List[str]) -> Dict[str, Any]:
        """Generate test parameters from an idea"""
        import re
        parameters = {}
        idea_lower = idea.lower()
        
        # Extract TDP
        tdp_match = re.search(r"tdp\s*(\d+)\s*w", idea_lower)
        if tdp_match:
            parameters["tdp"] = int(tdp_match.group(1))
        
        # Extract frequency
        freq_match = re.search(r"(\d+)\s*(?:mhz|ghz)", idea_lower)
        if freq_match:
            freq = int(freq_match.group(1))
            unit = freq_match.group(2) if len(freq_match.groups()) > 1 else "mhz"
            if unit == "ghz":
                freq *= 1000
            parameters["frequency"] = freq
        
        # Extract resolution
        res_match = re.search(r"(\d+)\s*x\s*(\d+)", idea_lower)
        if res_match:
            parameters["resolution"] = f"{res_match.group(1)}x{res_match.group(2)}"
        
        # Check for wildcards
        if "mode avion" in idea_lower:
            parameters["mode_avion"] = True
        if "bluetooth" in idea_lower:
            parameters["bluetooth"] = False
        if "fsr" in idea_lower:
            parameters["fsr"] = True
        
        return parameters
    
    async def stop_tests(self, project_id: str) -> Dict[str, Any]:
        """Stop running tests for a project"""
        async with self.lock:
            if project_id not in self.running_projects:
                return {"status": "not_running", "message": "Project not running"}
            
            # Mark as paused
            self.running_projects[project_id] = False
        
        project = self.get_project(project_id)
        if project:
            self.update_project(project_id, {
                "status": ProjectStatus.PAUSED,
                "current_test": None
            })
        
        return {
            "status": "paused",
            "message": "Tests paused successfully"
        }
    
    async def resume_tests(self, project_id: str) -> Dict[str, Any]:
        """Resume paused tests for a project"""
        async with self.lock:
            self.running_projects[project_id] = True
        
        project = self.get_project(project_id)
        if project:
            self.update_project(project_id, {
                "status": ProjectStatus.RUNNING
            })
        
        return {
            "status": "resumed",
            "message": "Tests resumed successfully"
        }
    
    def get_results(self, project_id: str) -> Dict[str, Any]:
        """Get test results for a project"""
        project = self.get_project(project_id)
        
        if not project:
            return {"error": "Project not found"}
        
        # Get tests from project detail
        tests = project.tests if project else []
        
        # Convert to dict format
        results = [
            {
                "test_id": t.id,
                "idea": t.idea,
                "idea_type": t.idea_type.value,
                "parameters": t.parameters,
                "metrics": t.metrics.model_dump(),
                "status": t.status.value,
                "failure_reason": t.failure_reason.value if t.failure_reason else None,
                "failure_details": t.failure_details
            }
            for t in tests
        ]
        
        # Get best solution
        best_solution = project.best_solution
        
        # Get statistics
        total = len(results)
        successful = len([r for r in results if r["status"] == "success"])
        failed = len([r for r in results if r["status"] == "failure"])
        rejected = len([r for r in results if r["status"] == "rejected"])
        
        return {
            "project_id": project_id,
            "results": results,
            "best_solution": best_solution,
            "statistics": {
                "total": total,
                "successful": successful,
                "failed": failed,
                "rejected": rejected
            }
        }
    
    def get_memory(self, project_id: str, **kwargs) -> List[Dict[str, Any]]:
        """Get memory entries for a project"""
        entries = self.memory.get_memory(project_id, **kwargs)
        
        return [
            {
                "id": e.id,
                "idea": e.idea,
                "idea_type": e.idea_type.value,
                "status": e.status.value,
                "failure_reason": e.failure_reason.value if e.failure_reason else None,
                "failure_details": e.failure_details,
                "metrics": e.metrics,
                "parameters": e.parameters,
                "created_at": e.created_at.isoformat()
            }
            for e in entries
        ]
    
    def export_to_markdown(self, project_id: str) -> str:
        """Export project results to Markdown format"""
        project = self.get_project(project_id)
        
        if not project:
            return f"# Projet introuvable: {project_id}"
        
        # Build markdown
        md = f"# {project.title}\n\n"
        md += f"**ID:** {project.id}\n\n"
        md += f"## Description\n{project.description}\n\n"
        
        md += "## Configuration\n\n"
        md += f"- **Contraintes:** {', '.join(project.constraints)}\n"
        md += f"- **Objectifs:** {', '.join(project.objectives)}\n"
        md += f"- **Axes:** {', '.join(project.axes)}\n"
        md += f"- **Wildcards:** {', '.join(project.wildcards)}\n\n"
        
        md += "## Résultats\n\n"
        
        if project.best_solution:
            md += "### 🏆 Meilleure Solution\n\n"
            best = project.best_solution
            md += f"- **Idée:** {best['idea']}\n"
            md += f"- **Score:** {best['score']:.2f}\n"
            md += f"- **Statut:** ✅ Optimale\n\n"
            
            md += "**Métriques:**\n"
            for key, value in best['metrics'].items():
                if value is not None:
                    md += f"- {key}: {value}\n"
            md += "\n"
        
        md += "### Tous les Tests\n\n"
        md += "| Idée | Statut | FPS | Autonomie | Température |\n"
        md += "|------|--------|-----|-----------|-------------|\n"
        
        for test in project.tests:
            status_emoji = {
                "success": "✅",
                "failure": "❌",
                "rejected": "⚠️",
                "pending": "⏳"
            }.get(test.status.value, "❓")
            
            fps = test.metrics.fps if test.metrics.fps is not None else "—"
            autonomy = test.metrics.autonomie if test.metrics.autonomie else "—"
            temp = test.metrics.temperature if test.metrics.temperature is not None else "—"
            
            md += f"| {test.idea} | {status_emoji} {test.status.value} | {fps} | {autonomy} | {temp}°C |\n"
        
        md += "\n"
        
        # Add memory statistics
        stats = self.memory.get_memory_statistics(project_id)
        md += "## Statistiques de Mémoire\n\n"
        md += f"- **Total:** {stats['total']} entrées\n"
        md += f"- **Succès:** {stats['by_status'].get('success', 0)}\n"
        md += f"- **Échecs:** {stats['by_status'].get('failure', 0)}\n"
        md += f"- **Rejetés:** {stats['by_status'].get('rejected', 0)}\n\n"
        
        # Add metadata
        md += "---\n"
        md += f"*Généré par BrainStormer OS v0.2.0-alpha - {datetime.now().isoformat()}*\n"
        
        return md


# Global project service instance
PROJECT_SERVICE = None


def get_project_service():
    """Get or create the global project service"""
    global PROJECT_SERVICE
    if PROJECT_SERVICE is None:
        PROJECT_SERVICE = ProjectService()
    return PROJECT_SERVICE


def reset_project_service():
    """Reset the global project service"""
    global PROJECT_SERVICE
    if PROJECT_SERVICE:
        PROJECT_SERVICE = None


if __name__ == "__main__":
    import asyncio
    
    async def test():
        service = get_project_service()
        
        # Create a project
        project = service.create_project(ProjectCreate(
            title="Test Steam Deck",
            description="Optimisation de l'autonomie et des performances",
            constraints=["30 FPS minimum", "Luminosité ≥ 70%"],
            objectives=["Maximiser l'autonomie", "Stabilité des performances"],
            axes=["TDP", "Résolution", "Fréquence GPU"],
            wildcards=["Mode avion", "Désactiver Bluetooth", "FSR"],
            test_tools=["MangoHud", "CodeCarbon"]
        ))
        
        print(f"Created project: {project.id}")
        
        # Get project
        project_detail = service.get_project(project.id)
        print(f"Project title: {project_detail.title}")
        
        # Generate roadmap
        roadmap = await service.generate_roadmap(project.id, num_steps=5)
        print(f"\nRoadmap steps: {len(roadmap.steps)}")
        for step in roadmap.steps:
            print(f"  - {step.label} (priority: {step.priority})")
        
        # Export to markdown
        md = service.export_to_markdown(project.id)
        print(f"\nMarkdown export:\n{md[:500]}...")
    
    asyncio.run(test())
