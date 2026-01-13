"""Metric collection from /proc filesystem, perf, and system calls."""

import os
import subprocess
import json
import csv
import time
from typing import Dict, List, Optional, Any
from pathlib import Path
import resource


class MetricCollector:
    """Collects system and process metrics from various Linux sources."""
    
    def __init__(self, output_dir: str = "output"):
        """Initialize the metric collector.
        
        Args:
            output_dir: Directory to store metric files
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.base_time = time.time()
        
    def read_proc_stat(self) -> Dict[str, Any]:
        """Read CPU statistics from /proc/stat."""
        stats = {}
        try:
            with open('/proc/stat', 'r') as f:
                for line in f:
                    if line.startswith('cpu '):
                        parts = line.split()
                        stats = {
                            'user': int(parts[1]),
                            'nice': int(parts[2]),
                            'system': int(parts[3]),
                            'idle': int(parts[4]),
                            'iowait': int(parts[5]) if len(parts) > 5 else 0,
                            'irq': int(parts[6]) if len(parts) > 6 else 0,
                            'softirq': int(parts[7]) if len(parts) > 7 else 0,
                            'steal': int(parts[8]) if len(parts) > 8 else 0,
                            'guest': int(parts[9]) if len(parts) > 9 else 0,
                            'guest_nice': int(parts[10]) if len(parts) > 10 else 0
                        }
                        break
        except Exception as e:
            print(f"Error reading /proc/stat: {e}")
        return stats
    
    def read_proc_pid_stat(self, pid: int) -> Dict[str, Any]:
        """Read process statistics from /proc/[pid]/stat."""
        stats = {}
        try:
            with open(f'/proc/{pid}/stat', 'r') as f:
                data = f.read().split()
                if len(data) >= 24:
                    stats = {
                        'pid': int(data[0]),
                        'comm': data[1].strip('()'),
                        'state': data[2],
                        'ppid': int(data[3]),
                        'pgrp': int(data[4]),
                        'session': int(data[5]),
                        'tty_nr': int(data[6]),
                        'tpgid': int(data[7]),
                        'flags': int(data[8]),
                        'minflt': int(data[9]),  # Minor page faults
                        'cminflt': int(data[10]),  # Child minor page faults
                        'majflt': int(data[11]),  # Major page faults
                        'cmajflt': int(data[12]),  # Child major page faults
                        'utime': int(data[13]),  # User time (clock ticks)
                        'stime': int(data[14]),  # System time (clock ticks)
                        'cutime': int(data[15]),
                        'cstime': int(data[16]),
                        'priority': int(data[17]),
                        'nice': int(data[18]),
                        'num_threads': int(data[19]),
                        'itrealvalue': int(data[20]),
                        'starttime': int(data[21]),
                        'vsize': int(data[22]),  # Virtual memory size
                        'rss': int(data[23]),  # Resident set size
                    }
                    # Context switches (voluntary and involuntary) - if available
                    if len(data) >= 42:
                        stats['voluntary_ctxt_switches'] = int(data[40])
                        stats['involuntary_ctxt_switches'] = int(data[41])
        except FileNotFoundError:
            pass  # Process may have terminated
        except Exception as e:
            print(f"Error reading /proc/{pid}/stat: {e}")
        return stats
    
    def read_proc_meminfo(self) -> Dict[str, int]:
        """Read memory information from /proc/meminfo."""
        meminfo = {}
        try:
            with open('/proc/meminfo', 'r') as f:
                for line in f:
                    parts = line.split(':')
                    if len(parts) == 2:
                        key = parts[0].strip()
                        value = parts[1].strip().split()[0]
                        meminfo[key] = int(value) * 1024  # Convert KB to bytes
        except Exception as e:
            print(f"Error reading /proc/meminfo: {e}")
        return meminfo
    
    def get_context_switches(self) -> Dict[str, int]:
        """Get system-wide context switches from /proc/stat."""
        switches = {'ctxt': 0}
        try:
            with open('/proc/stat', 'r') as f:
                for line in f:
                    if line.startswith('ctxt '):
                        switches['ctxt'] = int(line.split()[1])
                        break
        except Exception as e:
            print(f"Error reading context switches: {e}")
        return switches
    
    def get_process_rusage(self, pid: Optional[int] = None) -> Dict[str, Any]:
        """Get resource usage using getrusage system call.
        
        Args:
            pid: Process ID (None for current process)
        """
        if pid is None:
            # Get usage for current process
            usage = resource.getrusage(resource.RUSAGE_SELF)
            usage_children = resource.getrusage(resource.RUSAGE_CHILDREN)
            return {
                'utime': usage.ru_utime,
                'stime': usage.ru_stime,
                'maxrss': usage.ru_maxrss,  # Maximum resident set size (KB)
                'ixrss': usage.ru_ixrss,
                'idrss': usage.ru_idrss,
                'isrss': usage.ru_isrss,
                'minflt': usage.ru_minflt,
                'majflt': usage.ru_majflt,
                'nswap': usage.ru_nswap,
                'inblock': usage.ru_inblock,
                'oublock': usage.ru_oublock,
                'msgsnd': usage.ru_msgsnd,
                'msgrcv': usage.ru_msgrcv,
                'nsignals': usage.ru_nsignals,
                'nvcsw': usage.ru_nvcsw,  # Voluntary context switches
                'nivcsw': usage.ru_nivcsw,  # Involuntary context switches
                'child_utime': usage_children.ru_utime,
                'child_stime': usage_children.ru_stime,
                'child_maxrss': usage_children.ru_maxrss,
            }
        else:
            # For other processes, we need to use /proc or ps
            return self.read_proc_pid_stat(pid)
    
    def run_perf_stat(self, command: List[str], duration: Optional[float] = None) -> Dict[str, Any]:
        """Run perf stat on a command and parse output.
        
        Args:
            command: Command to run with perf
            duration: Duration to run perf (None = run until command completes)
        """
        perf_cmd = ['perf', 'stat', '-e', 
                   'cpu-cycles,instructions,cache-references,cache-misses,'
                   'page-faults,context-switches,cpu-migrations,branch-instructions,branch-misses',
                   '-x', ','] + command
        
        try:
            if duration:
                perf_cmd = ['timeout', str(duration)] + perf_cmd
            
            result = subprocess.run(
                perf_cmd,
                capture_output=True,
                text=True,
                stderr=subprocess.STDOUT
            )
            
            # Parse perf stat output (CSV format)
            perf_data = {}
            for line in result.stdout.split('\n'):
                if ',' in line and not line.startswith('#') and line.strip():
                    parts = [p.strip() for p in line.split(',')]
                    if len(parts) >= 2:
                        try:
                            value = float(parts[0])
                            metric_name = parts[-1]
                            perf_data[metric_name] = value
                        except ValueError:
                            pass
            
            return perf_data
        except FileNotFoundError:
            print("Warning: perf not found. Install perf to collect detailed metrics.")
            return {}
        except Exception as e:
            print(f"Error running perf stat: {e}")
            return {}
    
    def collect_system_metrics(self) -> Dict[str, Any]:
        """Collect system-wide metrics."""
        timestamp = time.time()
        metrics = {
            'timestamp': timestamp,
            'relative_time': timestamp - self.base_time,
            'cpu_stat': self.read_proc_stat(),
            'meminfo': self.read_proc_meminfo(),
            'context_switches': self.get_context_switches(),
        }
        return metrics
    
    def collect_process_metrics(self, pid: int) -> Dict[str, Any]:
        """Collect metrics for a specific process.
        
        Args:
            pid: Process ID to monitor
        """
        timestamp = time.time()
        proc_stat = self.read_proc_pid_stat(pid)
        rusage = self.get_process_rusage()  # Current process only
        
        metrics = {
            'timestamp': timestamp,
            'relative_time': timestamp - self.base_time,
            'pid': pid,
            'proc_stat': proc_stat,
            'rusage': rusage if pid == os.getpid() else {},
        }
        return metrics
    
    def save_metrics_json(self, metrics: List[Dict[str, Any]], filename: str):
        """Save metrics to JSON file.
        
        Args:
            metrics: List of metric dictionaries
            filename: Output filename
        """
        filepath = self.output_dir / filename
        with open(filepath, 'w') as f:
            json.dump(metrics, f, indent=2)
    
    def save_metrics_csv(self, metrics: List[Dict[str, Any]], filename: str):
        """Save metrics to CSV file (flattened structure).
        
        Args:
            metrics: List of metric dictionaries
            filename: Output filename
        """
        if not metrics:
            return
        
        filepath = self.output_dir / filename
        
        # Flatten nested dictionaries
        flattened = []
        for m in metrics:
            flat = self._flatten_dict(m)
            flattened.append(flat)
        
        # Get all keys
        all_keys = set()
        for flat in flattened:
            all_keys.update(flat.keys())
        
        # Write CSV
        with open(filepath, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=sorted(all_keys))
            writer.writeheader()
            writer.writerows(flattened)
    
    def _flatten_dict(self, d: Dict, parent_key: str = '', sep: str = '_') -> Dict:
        """Flatten nested dictionary."""
        items = []
        for k, v in d.items():
            new_key = f"{parent_key}{sep}{k}" if parent_key else k
            if isinstance(v, dict):
                items.extend(self._flatten_dict(v, new_key, sep=sep).items())
            else:
                items.append((new_key, v))
        return dict(items)

