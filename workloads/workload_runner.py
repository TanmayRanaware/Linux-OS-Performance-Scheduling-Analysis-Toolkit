"""Python interface to run C++ workload generators."""

import subprocess
import os
import sys
from pathlib import Path
from typing import Dict, List, Optional


class WorkloadRunner:
    """Interface to run C++ workload generators."""
    
    def __init__(self, workloads_dir: Optional[str] = None):
        """Initialize workload runner.
        
        Args:
            workloads_dir: Directory containing compiled workload executables
        """
        if workloads_dir is None:
            workloads_dir = Path(__file__).parent
        self.workloads_dir = Path(workloads_dir)
        self.executables = {
            'cpu': self.workloads_dir / 'cpu_workload',
            'memory': self.workloads_dir / 'memory_workload',
            'io': self.workloads_dir / 'io_workload',
        }
    
    def run_cpu_workload(self, num_threads: int = 4, duration: int = 10, 
                        iterations: int = 0, cpu_affinity: Optional[str] = None,
                        cwd: Optional[str] = None) -> subprocess.Popen:
        """Run CPU-bound workload.
        
        Args:
            num_threads: Number of threads to spawn
            duration: Duration in seconds (0 = run until stopped)
            iterations: Number of iterations per thread (0 = run until duration)
            cpu_affinity: CPU affinity mask (e.g., "0-3" or "0,2,4")
            cwd: Working directory for the process
        """
        cmd = [str(self.executables['cpu']), 
               '--threads', str(num_threads),
               '--duration', str(duration),
               '--iterations', str(iterations)]
        
        if cpu_affinity:
            cmd = ['taskset', '-c', cpu_affinity] + cmd
        
        return subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    
    def run_memory_workload(self, num_threads: int = 4, memory_size: str = "100M",
                           duration: int = 10, pages: int = 1024, touch_pages: bool = True,
                           cpu_affinity: Optional[str] = None, cwd: Optional[str] = None) -> subprocess.Popen:
        """Run memory-intensive workload.
        
        Args:
            num_threads: Number of threads to spawn
            memory_size: Memory size per thread (e.g., "100M", "1G")
            duration: Duration in seconds
            pages: Number of pages per chunk
            touch_pages: Whether to touch pages to force page faults
            cpu_affinity: CPU affinity mask
            cwd: Working directory
        """
        cmd = [str(self.executables['memory']),
               '--threads', str(num_threads),
               '--memory', memory_size,
               '--duration', str(duration),
               '--pages', str(pages)]
        
        if not touch_pages:
            cmd.append('--no-touch')
        
        if cpu_affinity:
            cmd = ['taskset', '-c', cpu_affinity] + cmd
        
        return subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    
    def run_io_workload(self, mode: str = "sequential", operation: str = "write",
                       filename: str = "/tmp/io_workload.dat", file_size: str = "100M",
                       block_size: str = "4K", duration: int = 10, num_threads: int = 1,
                       cpu_affinity: Optional[str] = None, cwd: Optional[str] = None) -> subprocess.Popen:
        """Run I/O-bound workload.
        
        Args:
            mode: "sequential" or "random"
            operation: "read" or "write"
            filename: File to use for I/O
            file_size: Size of file (e.g., "100M")
            block_size: Block size for I/O (e.g., "4K")
            duration: Duration in seconds
            num_threads: Number of threads
            cpu_affinity: CPU affinity mask
            cwd: Working directory
        """
        cmd = [str(self.executables['io']),
               '--mode', mode,
               '--operation', operation,
               '--file', filename,
               '--size', file_size,
               '--block-size', block_size,
               '--duration', str(duration),
               '--threads', str(num_threads)]
        
        if cpu_affinity:
            cmd = ['taskset', '-c', cpu_affinity] + cmd
        
        return subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    
    def check_executables(self) -> Dict[str, bool]:
        """Check if workload executables exist."""
        status = {}
        for name, path in self.executables.items():
            status[name] = path.exists() and os.access(path, os.X_OK)
        return status

