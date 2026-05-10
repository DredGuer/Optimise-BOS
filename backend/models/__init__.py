"""Pydantic models for BrainStormer OS"""
from datetime import datetime
from enum import Enum
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, ConfigDict


class ProjectStatus(str, Enum):
    """Status of a project"""
    PENDING = "pending"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"


class TestStatus(str, Enum):
    """Status of a test"""
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILURE = "failure"
    REJECTED = "rejected"


class FailureReason(str, Enum):
    """Classification of failure reasons"""
    LOGIC = "logic"  # Logical inconsistency
    CONSTRAINT = "constraint"  # Constraint violated
    PERFORMANCE = "performance"  # Performance issue
    TECHNICAL = "technical"  # Technical error
    TIMEOUT = "timeout"  # Test timeout


class IdeaType(str, Enum):
    """Type of idea"""
    AXIS = "axis"
    WILDCARD = "wildcard"
    CUSTOM = "custom"


# Test Metrics
class TestMetrics(BaseModel):
    """Metrics collected during a test"""
    fps: Optional[float] = None
    autonomy: Optional[str] = None  # e.g., "4h15"
    temperature: Optional[float] = None  # in Celsius
    power_consumption: Optional[float] = None  # in Watts
    latency: Optional[float] = None  # in ms
    cpu_usage: Optional[float] = None  # percentage
    gpu_usage: Optional[float] = None  # percentage
    memory_usage: Optional[float] = None  # in MB
    execution_time: Optional[float] = None  # in seconds
    carbon_footprint: Optional[float] = None  # in gCO2eq


# Test Result
class TestResult(BaseModel):
    """Result of a single test"""
    id: str
    idea: str
    idea_type: IdeaType = IdeaType.CUSTOM
    parameters: Dict[str, Any] = Field(default_factory=dict)
    metrics: TestMetrics = Field(default_factory=TestMetrics)
    status: TestStatus = TestStatus.PENDING
    failure_reason: Optional[FailureReason] = None
    failure_details: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    execution_time: Optional[float] = None


# Project Create
class ProjectCreate(BaseModel):
    """Request model for creating a new project"""
    title: str = Field(..., min_length=1, max_length=200, description="Project title")
    description: str = Field(default="", max_length=2000, description="Project description")
    constraints: List[str] = Field(default_factory=list, description="List of constraints")
    objectives: List[str] = Field(default_factory=list, description="List of objectives")
    axes: List[str] = Field(default_factory=list, description="Initial axes to explore")
    wildcards: List[str] = Field(default_factory=list, description="Wildcard ideas")
    test_tools: List[str] = Field(
        default_factory=lambda: ["MangoHud", "CodeCarbon"],
        description="Tools to use for testing"
    )
    
    # Device connection configuration
    device_type: Optional[str] = Field(default=None, max_length=50, description="Type of device (Steam Deck, PC, Server, Custom)")
    device_host: Optional[str] = Field(default=None, max_length=255, description="Device IP address or hostname")
    device_port: int = Field(default=22, ge=1, le=65535, description="SSH port for connection")
    device_user: Optional[str] = Field(default=None, max_length=100, description="SSH username")
    device_auth_type: str = Field(default="password", description="Authentication type: password, key, none")
    device_password: Optional[str] = Field(default=None, max_length=255, description="Device password (use SSH keys for security)")
    device_key_path: Optional[str] = Field(default=None, max_length=500, description="Path to SSH private key")
    
    # Custom commands for automation
    setup_commands: List[str] = Field(default_factory=list, description="Commands to run before test")
    measure_commands: List[str] = Field(default_factory=list, description="Commands to collect metrics")
    cleanup_commands: List[str] = Field(default_factory=list, description="Commands to run after test")


# Project Response
class ProjectResponse(BaseModel):
    """Response model for a project"""
    id: str
    title: str
    description: str
    constraints: List[str]
    objectives: List[str]
    axes: List[str]
    wildcards: List[str]
    test_tools: List[str]
    
    # Device connection info
    device_type: Optional[str] = None
    device_host: Optional[str] = None
    device_port: int = 22
    
    status: ProjectStatus
    current_test: Optional[str] = None
    progress: str = "0/0"
    created_at: datetime
    updated_at: datetime
    total_tests: int = 0
    successful_tests: int = 0
    failed_tests: int = 0
    best_solution: Optional[Dict[str, Any]] = None


# Project Detail
class ProjectDetail(BaseModel):
    """Detailed response model for a project"""
    id: str
    title: str
    description: str
    constraints: List[str]
    objectives: List[str]
    axes: List[str]
    wildcards: List[str]
    test_tools: List[str]
    
    # Device connection configuration
    device_type: Optional[str] = None
    device_host: Optional[str] = None
    device_port: int = 22
    device_user: Optional[str] = None
    device_auth_type: str = "password"
    
    # Custom commands
    setup_commands: List[str] = Field(default_factory=list)
    measure_commands: List[str] = Field(default_factory=list)
    cleanup_commands: List[str] = Field(default_factory=list)
    
    status: ProjectStatus
    current_test: Optional[str] = None
    progress: str
    created_at: datetime
    updated_at: datetime
    tests: List[TestResult] = Field(default_factory=list)
    best_solution: Optional[Dict[str, Any]] = None
    memory_summary: Dict[str, int] = Field(default_factory=dict)


# Test Request
class TestRequest(BaseModel):
    """Request to run tests"""
    max_tests: Optional[int] = None
    test_mode: str = "full"  # full, quick, custom


# Roadmap Generation
class RoadmapStep(BaseModel):
    """A step in the test roadmap"""
    id: str
    label: str
    idea_type: IdeaType = IdeaType.AXIS
    parameters: Dict[str, Any] = Field(default_factory=dict)
    priority: int = 0
    dependencies: List[str] = Field(default_factory=list)
    status: str = "pending"  # pending, validated, rejected


class RoadmapResponse(BaseModel):
    """Generated roadmap response"""
    project_id: str
    steps: List[RoadmapStep] = Field(default_factory=list)
    validation_required: bool = True
    generated_at: datetime = Field(default_factory=datetime.now)


# Memory Entry
class MemoryEntry(BaseModel):
    """An entry in the project memory"""
    id: str
    project_id: str
    idea: str
    idea_type: IdeaType = IdeaType.CUSTOM
    parameters: Dict[str, Any] = Field(default_factory=dict)
    test_id: Optional[str] = None
    status: TestStatus = TestStatus.PENDING
    failure_reason: Optional[FailureReason] = None
    failure_details: Optional[str] = None
    metrics: TestMetrics = Field(default_factory=TestMetrics)
    created_at: datetime = Field(default_factory=datetime.now)
    entry_metadata: Dict[str, Any] = Field(default_factory=dict)


# Health Check
class HealthResponse(BaseModel):
    """API health check response"""
    status: str = "ok"
    version: str = "0.2.0-alpha"
    ollama_connected: bool = False
    ollama_model: Optional[str] = None
    database_connected: bool = False
    active_projects: int = 0
    queue_size: int = 0


# Error Response
class ErrorResponse(BaseModel):
    """Standard error response"""
    error: str
    detail: Optional[str] = None
    status_code: int = 400


# API Token Generation
class TokenResponse(BaseModel):
    """API token response"""
    token: str
    generated_at: datetime = Field(default_factory=datetime.now)
    expires_at: Optional[datetime] = None


# Filter Validation
class FilterValidation(BaseModel):
    """Result of logic filter validation"""
    idea: str
    is_valid: bool
    reason: Optional[str] = None
    suggestions: List[str] = Field(default_factory=list)
    confidence: float = 0.0


# Solution Ranking
class SolutionRanking(BaseModel):
    """Ranked solution with score"""
    test_id: str
    idea: str
    score: float
    metrics: TestMetrics
    rank: int
    is_optimal: bool = False
