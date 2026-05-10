"""
Device Manager Service for BrainStormer OS
Manages connections to remote devices and executes commands
"""

import asyncio
from typing import Optional, List, Dict, Any
from dataclasses import dataclass

from backend.models import ProjectDetail
from backend.database import DBProject
from backend.services.ssh_executor import SSHConfig, SSHResult, get_ssh_executor


@dataclass
class DeviceConfig:
    """Configuration for a device from project data"""
    device_type: Optional[str] = None
    device_host: Optional[str] = None
    device_port: int = 22
    device_user: Optional[str] = None
    device_auth_type: str = "password"
    device_password: Optional[str] = None
    device_key_path: Optional[str] = None


class DeviceManager:
    """Manages device connections and command execution"""
    
    def __init__(self):
        self.ssh_executor = get_ssh_executor()
    
    def from_project(self, project: DBProject) -> DeviceConfig:
        """
        Create DeviceConfig from a DBProject
        
        Args:
            project: Database project model
        
        Returns:
            DeviceConfig with connection parameters
        """
        return DeviceConfig(
            device_type=project.device_type,
            device_host=project.device_host,
            device_port=project.device_port or 22,
            device_user=project.device_user,
            device_auth_type=project.device_auth_type or "password",
            device_password=project.device_password,
            device_key_path=project.device_key_path
        )
    
    def to_ssh_config(self, device_config: DeviceConfig) -> SSHConfig:
        """
        Convert DeviceConfig to SSHConfig
        
        Args:
            device_config: Device configuration
        
        Returns:
            SSHConfig for SSH executor
        """
        return SSHConfig(
            host=device_config.device_host or "",
            port=device_config.device_port,
            username=device_config.device_user or "",
            auth_type=device_config.device_auth_type,
            password=device_config.device_password,
            key_path=device_config.device_key_path
        )
    
    async def test_connection(self, project: DBProject) -> SSHResult:
        """
        Test connection to the device configured in a project
        
        Args:
            project: Database project model
        
        Returns:
            SSHResult indicating connection success
        """
        device_config = self.from_project(project)
        
        if not device_config.device_host:
            return SSHResult(
                success=False,
                error_message="No device host configured"
            )
        
        ssh_config = self.to_ssh_config(device_config)
        return await self.ssh_executor.test_connection(ssh_config)
    
    async def execute_setup_commands(self, project: DBProject) -> List[SSHResult]:
        """
        Execute setup commands on the device
        
        Args:
            project: Database project model
        
        Returns:
            List of SSHResult for each command
        """
        device_config = self.from_project(project)
        
        if not device_config.device_host or not project.setup_commands:
            return []
        
        ssh_config = self.to_ssh_config(device_config)
        return await self.ssh_executor.execute_commands(
            ssh_config,
            project.setup_commands,
            timeout_per_cmd=30
        )
    
    async def execute_measure_commands(self, project: DBProject) -> List[SSHResult]:
        """
        Execute measurement commands on the device
        
        Args:
            project: Database project model
        
        Returns:
            List of SSHResult for each command
        """
        device_config = self.from_project(project)
        
        if not device_config.device_host or not project.measure_commands:
            return []
        
        ssh_config = self.to_ssh_config(device_config)
        return await self.ssh_executor.execute_commands(
            ssh_config,
            project.measure_commands,
            timeout_per_cmd=60
        )
    
    async def execute_cleanup_commands(self, project: DBProject) -> List[SSHResult]:
        """
        Execute cleanup commands on the device
        
        Args:
            project: Database project model
        
        Returns:
            List of SSHResult for each command
        """
        device_config = self.from_project(project)
        
        if not device_config.device_host or not project.cleanup_commands:
            return []
        
        ssh_config = self.to_ssh_config(device_config)
        return await self.ssh_executor.execute_commands(
            ssh_config,
            project.cleanup_commands,
            timeout_per_cmd=30
        )
    
    async def run_full_test_sequence(
        self,
        project: DBProject,
        test_command: str
    ) -> Dict[str, Any]:
        """
        Run complete test sequence: setup -> test -> measure -> cleanup
        
        Args:
            project: Database project model
            test_command: The main test command to execute
        
        Returns:
            Dictionary with results for each phase
        """
        results = {
            'setup': [],
            'test': None,
            'measure': [],
            'cleanup': []
        }
        
        device_config = self.from_project(project)
        
        if not device_config.device_host:
            return {
                'error': 'No device configured',
                'success': False
            }
        
        ssh_config = self.to_ssh_config(device_config)
        
        # 1. Setup phase
        if project.setup_commands:
            results['setup'] = await self.ssh_executor.execute_commands(
                ssh_config,
                project.setup_commands,
                timeout_per_cmd=30
            )
            # Check if setup failed
            if any(not r.success for r in results['setup']):
                results['error'] = 'Setup commands failed'
                results['success'] = False
                return results
        
        # 2. Main test command
        results['test'] = await self.ssh_executor.execute_command(
            ssh_config,
            test_command,
            timeout=300  # 5 minutes for main test
        )
        
        if not results['test'].success:
            results['error'] = f"Test command failed: {results['test'].error_message}"
            results['success'] = False
            return results
        
        # 3. Measure phase
        if project.measure_commands:
            results['measure'] = await self.ssh_executor.execute_commands(
                ssh_config,
                project.measure_commands,
                timeout_per_cmd=60
            )
        
        # 4. Cleanup phase
        if project.cleanup_commands:
            results['cleanup'] = await self.ssh_executor.execute_commands(
                ssh_config,
                project.cleanup_commands,
                timeout_per_cmd=30
            )
        
        results['success'] = True
        return results


# Global device manager instance
DEVICE_MANAGER = None


def get_device_manager():
    """Get or create the global device manager instance"""
    global DEVICE_MANAGER
    if DEVICE_MANAGER is None:
        DEVICE_MANAGER = DeviceManager()
    return DEVICE_MANAGER
