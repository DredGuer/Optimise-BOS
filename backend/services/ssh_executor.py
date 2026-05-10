"""
SSH Executor Service for BrainStormer OS
Executes commands on remote devices via SSH
"""

import asyncio
import os
from typing import Optional, Dict, Any, List, Tuple
from dataclasses import dataclass

try:
    import asyncssh
    SSH_AVAILABLE = True
except ImportError:
    SSH_AVAILABLE = False


@dataclass
class SSHConfig:
    """Configuration for SSH connection"""
    host: str
    port: int = 22
    username: str = ""
    auth_type: str = "password"
    password: Optional[str] = None
    key_path: Optional[str] = None
    known_hosts: Optional[str] = None


@dataclass
class SSHResult:
    """Result of an SSH command execution"""
    success: bool
    stdout: str = ""
    stderr: str = ""
    exit_code: int = 0
    error_message: Optional[str] = None


class SSHExecutor:
    """Executes SSH commands on remote devices"""
    
    def __init__(self):
        self.connections: Dict[str, asyncssh.SSHClientConnection] = {}
    
    async def execute_command(
        self,
        config: SSHConfig,
        command: str,
        timeout: int = 300
    ) -> SSHResult:
        """
        Execute a single command via SSH
        
        Args:
            config: SSH connection configuration
            command: Command to execute
            timeout: Timeout in seconds (default: 300 = 5 minutes)
        
        Returns:
            SSHResult with success status and output
        """
        if not SSH_AVAILABLE:
            return SSHResult(
                success=False,
                error_message="asyncssh library not installed. Install with: pip install asyncssh"
            )
        
        try:
            # Build connection arguments
            connect_kwargs = {
                'host': config.host,
                'port': config.port,
                'username': config.username,
                'known_hosts': config.known_hosts
            }
            
            # Handle authentication
            if config.auth_type == "password" and config.password:
                connect_kwargs['password'] = config.password
            elif config.auth_type == "key" and config.key_path:
                # Expand user home directory
                key_path = os.path.expanduser(config.key_path)
                if os.path.exists(key_path):
                    connect_kwargs['client_keys'] = [key_path]
                else:
                    return SSHResult(
                        success=False,
                        error_message=f"SSH key not found at: {key_path}"
                    )
            
            # Connect and execute
            async with asyncssh.connect(**connect_kwargs) as conn:
                result = await asyncio.wait_for(
                    conn.run(command),
                    timeout=timeout
                )
                
                return SSHResult(
                    success=result.exit_status == 0,
                    stdout=result.stdout,
                    stderr=result.stderr,
                    exit_code=result.exit_status
                )
                
        except asyncssh.Error as e:
            return SSHResult(
                success=False,
                error_message=f"SSH error: {str(e)}"
            )
        except asyncio.TimeoutError:
            return SSHResult(
                success=False,
                error_message=f"Command timed out after {timeout} seconds"
            )
        except Exception as e:
            return SSHResult(
                success=False,
                error_message=f"Unexpected error: {str(e)}"
            )
    
    async def execute_commands(
        self,
        config: SSHConfig,
        commands: List[str],
        timeout_per_cmd: int = 60
    ) -> List[SSHResult]:
        """
        Execute multiple commands sequentially via SSH
        
        Args:
            config: SSH connection configuration
            commands: List of commands to execute
            timeout_per_cmd: Timeout for each command in seconds
        
        Returns:
            List of SSHResult for each command
        """
        results = []
        
        if not commands:
            return results
        
        # For password auth, we need to reconnect for each command
        # For key auth, we can reuse the connection
        if config.auth_type == "key" and config.key_path:
            # Reuse connection for key-based auth
            key_path = os.path.expanduser(config.key_path)
            if not os.path.exists(key_path):
                return [SSHResult(
                    success=False,
                    error_message=f"SSH key not found at: {key_path}"
                )]
            
            connect_kwargs = {
                'host': config.host,
                'port': config.port,
                'username': config.username,
                'client_keys': [key_path],
                'known_hosts': config.known_hosts
            }
            
            try:
                async with asyncssh.connect(**connect_kwargs) as conn:
                    for cmd in commands:
                        try:
                            result = await asyncio.wait_for(
                                conn.run(cmd),
                                timeout=timeout_per_cmd
                            )
                            results.append(SSHResult(
                                success=result.exit_status == 0,
                                stdout=result.stdout,
                                stderr=result.stderr,
                                exit_code=result.exit_status
                            ))
                        except asyncio.TimeoutError:
                            results.append(SSHResult(
                                success=False,
                                error_message=f"Command timed out: {cmd}"
                            ))
                        except Exception as e:
                            results.append(SSHResult(
                                success=False,
                                error_message=f"Error executing '{cmd}': {str(e)}"
                            ))
            except asyncssh.Error as e:
                results.append(SSHResult(
                    success=False,
                    error_message=f"SSH connection error: {str(e)}"
                ))
        else:
            # Password auth - reconnect for each command
            for cmd in commands:
                result = await self.execute_command(config, cmd, timeout_per_cmd)
                results.append(result)
                # Stop if connection failed
                if not result.success and "SSH error" in (result.error_message or ""):
                    break
        
        return results
    
    async def test_connection(self, config: SSHConfig) -> SSHResult:
        """
        Test SSH connection to a device
        
        Args:
            config: SSH connection configuration
        
        Returns:
            SSHResult indicating connection success
        """
        return await self.execute_command(config, "echo 'BrainStormer OS - Connection Test'")


# Global SSH executor instance
SSH_EXECUTOR = None


def get_ssh_executor():
    """Get or create the global SSH executor instance"""
    global SSH_EXECUTOR
    if SSH_EXECUTOR is None:
        SSH_EXECUTOR = SSHExecutor()
    return SSH_EXECUTOR
