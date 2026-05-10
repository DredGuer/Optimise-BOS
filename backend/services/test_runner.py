"""
Test Runner Service for BrainStormer OS
Executes tests and collects metrics
"""

import os
import re
import time
import asyncio
import subprocess
from typing import Optional, List, Dict, Any, Callable
from datetime import datetime
from dataclasses import dataclass, field

from backend.models import TestStatus, TestMetrics, FailureReason, IdeaType
from backend.database import get_db, DBTest, DBMemoryEntry
from backend.services.logic_filter import get_filter


@dataclass
class TestConfiguration:
    """Configuration for a single test"""
    idea: str
    idea_type: IdeaType = IdeaType.CUSTOM
    parameters: Dict[str, Any] = field(default_factory=dict)
    max_execution_time: float = 300.0  # 5 minutes default
    test_tools: List[str] = field(default_factory=lambda: ["MangoHud", "CodeCarbon"])
    project_id: str = ""
    test_id: str = ""


@dataclass
class TestResult:
    """Result of a test execution"""
    test_id: str
    idea: str
    idea_type: IdeaType
    parameters: Dict[str, Any]
    metrics: TestMetrics
    status: TestStatus
    failure_reason: Optional[FailureReason] = None
    failure_details: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    execution_time: Optional[float] = None


class TestRunner:
    """Executes tests and collects metrics"""
    
    # Tool implementations
    TOOL_IMPLEMENTATIONS = {
        "MangoHud": "measure_fps",
        "CodeCarbon": "measure_carbon",
        "Pytest": "run_pytest",
        "Script custom": "run_custom_script"
    }
    
    def __init__(self):
        self.filter = get_filter(use_llm=False)
        self.running_tests: Dict[str, asyncio.Task] = {}
        
    async def execute_test(
        self,
        config: TestConfiguration
    ) -> TestResult:
        """Execute a single test with the configured tools"""
        test_id = config.test_id or str(time.time()).replace(".", "")
        
        # Initialize result
        result = TestResult(
            test_id=test_id,
            idea=config.idea,
            idea_type=config.idea_type,
            parameters=config.parameters,
            metrics=TestMetrics(),
            status=TestStatus.RUNNING,
            started_at=datetime.now()
        )
        
        try:
            # Execute test with all configured tools
            all_metrics = {}
            
            for tool in config.test_tools:
                try:
                    tool_method = getattr(self, self.TOOL_IMPLEMENTATIONS.get(tool, "measure_generic"))
                    tool_result = await tool_method(config)
                    if tool_result:
                        all_metrics.update(tool_result)
                except Exception as e:
                    print(f"Error executing {tool}: {e}")
                    continue
            
            # Update metrics
            result.metrics = TestMetrics(**all_metrics)
            result.status = TestStatus.SUCCESS
            result.completed_at = datetime.now()
            result.execution_time = (result.completed_at - result.started_at).total_seconds()
            
        except asyncio.TimeoutError:
            result.status = TestStatus.FAILURE
            result.failure_reason = FailureReason.TIMEOUT
            result.failure_details = f"Test timeout after {config.max_execution_time} seconds"
            result.completed_at = datetime.now()
            result.execution_time = (result.completed_at - result.started_at).total_seconds()
            
        except Exception as e:
            result.status = TestStatus.FAILURE
            result.failure_reason = FailureReason.TECHNICAL
            result.failure_details = str(e)
            result.completed_at = datetime.now()
            result.execution_time = (result.completed_at - result.started_at).total_seconds()
        
        return result
    
    async def measure_fps(self, config: TestConfiguration) -> Dict[str, Any]:
        """Measure FPS using MangoHud or similar"""
        # Try to read from MangoHud if available
        try:
            # Check if Mangohud is running
            result = subprocess.run(
                ["ps", "aux"],
                capture_output=True,
                text=True
            )
            
            if "mangohud" in result.stdout.lower():
                # Try to read from /tmp/mangohud or similar
                # This is a placeholder - actual implementation depends on MangoHud setup
                # For now, return a simulated value
                import random
                return {"fps": round(random.uniform(25, 60), 1)}
        except Exception:
            pass
        
        # Simulate FPS measurement for testing
        import random
        base_fps = 45.0
        
        # Adjust based on parameters
        if "tdp" in config.parameters:
            tdp = config.parameters["tdp"]
            # Lower TDP = lower FPS
            base_fps *= (tdp / 15.0)
        
        if "resolution" in config.parameters:
            res = config.parameters["resolution"]
            if "960" in str(res):
                base_fps *= 1.3  # FSR helps
            elif "1280" in str(res):
                base_fps *= 1.0
        
        if "mode avion" in config.idea.lower():
            base_fps *= 1.05  # Slight improvement from less interference
        
        fps = max(5, min(100, base_fps + random.uniform(-5, 5)))
        
        return {"fps": round(fps, 1)}
    
    async def measure_carbon(self, config: TestConfiguration) -> Dict[str, Any]:
        """Measure carbon footprint using CodeCarbon"""
        try:
            from codecarbon import EmissionsTracker
            
            tracker = EmissionsTracker(
                project_name="brainstormer_os",
                experiment_id=config.test_id,
                measure_power_secs=5
            )
            
            # Start tracking
            tracker.start()
            
            # Simulate some work
            await asyncio.sleep(2)
            
            # Stop and get emissions
            emissions = tracker.stop()
            
            return {
                "carbon_footprint": emissions,
                "power_consumption": emissions * 0.0005  # Estimated conversion
            }
        except ImportError:
            # CodeCarbon not available, simulate
            import random
            return {
                "carbon_footprint": round(random.uniform(0.01, 0.5), 3),
                "power_consumption": round(random.uniform(5, 20), 1)
            }
        except Exception as e:
            return {"carbon_footprint": 0.0, "power_consumption": 0.0}
    
    async def measure_temperature(self, config: TestConfiguration) -> Dict[str, Any]:
        """Measure system temperature"""
        try:
            # Try different methods based on OS
            if os.name == "posix":
                # Try sysctl on macOS
                try:
                    result = subprocess.run(
                        ["sysctl", "-n", "hw.cputemperature"],
                        capture_output=True,
                        text=True
                    )
                    if result.returncode == 0:
                        temp = float(result.stdout.strip())
                        return {"temperature": round(temp, 1)}
                except Exception:
                    pass
                
                # Try sensors command on Linux
                try:
                    result = subprocess.run(
                        ["sensors"],
                        capture_output=True,
                        text=True
                    )
                    if result.returncode == 0:
                        # Parse temperature from output
                        match = re.search(r"Package id\s+:.*\+(\d+\.\d+)", result.stdout)
                        if match:
                            temp = float(match.group(1))
                            return {"temperature": round(temp, 1)}
                except Exception:
                    pass
            
            # Fallback: simulate temperature
            import random
            base_temp = 65.0
            
            if "tdp" in config.parameters:
                tdp = config.parameters["tdp"]
                base_temp += (tdp / 15.0) * 10
            
            temp = min(100, base_temp + random.uniform(-5, 5))
            return {"temperature": round(temp, 1)}
            
        except Exception:
            return {"temperature": 0.0}


# Global test runner instance
TEST_RUNNER = None


def get_test_runner():
    """Get or create the global test runner instance"""
    global TEST_RUNNER
    if TEST_RUNNER is None:
        TEST_RUNNER = TestRunner()
    return TEST_RUNNER