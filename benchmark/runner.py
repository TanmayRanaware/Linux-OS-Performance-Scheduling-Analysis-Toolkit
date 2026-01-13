"""Benchmark runner to execute workloads with metric collection."""

import subprocess
import time
import os
import sys
from pathlib import Path
from typing import Dict, List, Optional, Any
import json
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from collector import MetricCollector
from workloads.workload_runner import WorkloadRunner


class BenchmarkRunner:
    """Runs workloads and collects metrics."""
    
    def __init__(self, output_dir: str = "output"):
        """Initialize benchmark runner.
        
        Args:
            output_dir: Directory to store results
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.collector = MetricCollector(output_dir=str(self.output_dir))
        self.workload_runner = WorkloadRunner()
        self.runs = []
    
    def run_benchmark(self, workload_type: str, workload_params: Dict[str, Any],
                     duration: int, cpu_affinity: Optional[str] = None,
                     collect_interval: float = 0.5, run_id: Optional[str] = None) -> Dict[str, Any]:
        """Run a benchmark with metric collection.
        
        Args:
            workload_type: Type of workload ('cpu', 'memory', 'io')
            workload_params: Parameters for the workload
            duration: Duration of the workload in seconds
            cpu_affinity: CPU affinity mask (e.g., "0-3")
            collect_interval: Interval between metric collections (seconds)
            run_id: Unique identifier for this run
            
        Returns:
            Dictionary containing benchmark results
        """
        if run_id is None:
            run_id = f"{workload_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        print(f"Starting benchmark: {run_id}")
        print(f"Workload type: {workload_type}, Duration: {duration}s")
        
        # Start metric collection
        metrics_history = []
        start_time = time.time()
        end_time = start_time + duration
        
        # Start workload
        process = None
        if workload_type == 'cpu':
            process = self.workload_runner.run_cpu_workload(
                cpu_affinity=cpu_affinity,
                **workload_params
            )
        elif workload_type == 'memory':
            process = self.workload_runner.run_memory_workload(
                cpu_affinity=cpu_affinity,
                **workload_params
            )
        elif workload_type == 'io':
            process = self.workload_runner.run_io_workload(
                cpu_affinity=cpu_affinity,
                **workload_params
            )
        else:
            raise ValueError(f"Unknown workload type: {workload_type}")
        
        pid = process.pid
        print(f"Workload started with PID: {pid}")
        
        # Collect metrics during execution
        while time.time() < end_time and process.poll() is None:
            # Collect system metrics
            system_metrics = self.collector.collect_system_metrics()
            
            # Collect process metrics
            process_metrics = self.collector.collect_process_metrics(pid)
            
            combined_metrics = {
                'system': system_metrics,
                'process': process_metrics,
            }
            metrics_history.append(combined_metrics)
            
            time.sleep(collect_interval)
        
        # Wait for process to finish and collect output
        stdout, stderr = process.communicate()
        actual_duration = time.time() - start_time
        
        # Final metrics
        final_metrics = {
            'system': self.collector.collect_system_metrics(),
            'process': self.collector.collect_process_metrics(pid),
        }
        metrics_history.append(final_metrics)
        
        # Store results
        result = {
            'run_id': run_id,
            'workload_type': workload_type,
            'workload_params': workload_params,
            'cpu_affinity': cpu_affinity,
            'duration': actual_duration,
            'start_time': start_time,
            'end_time': time.time(),
            'pid': pid,
            'return_code': process.returncode,
            'stdout': stdout.decode() if stdout else '',
            'stderr': stderr.decode() if stderr else '',
            'metrics': metrics_history,
        }
        
        # Save metrics to files
        self._save_run_metrics(run_id, metrics_history)
        
        self.runs.append(result)
        print(f"Benchmark completed: {run_id}")
        
        return result
    
    def _save_run_metrics(self, run_id: str, metrics: List[Dict[str, Any]]):
        """Save metrics for a run to CSV and JSON."""
        json_filename = f"{run_id}_metrics.json"
        csv_filename = f"{run_id}_metrics.csv"
        
        self.collector.save_metrics_json(metrics, json_filename)
        self.collector.save_metrics_csv(metrics, csv_filename)
    
    def run_multiple(self, workload_configs: List[Dict[str, Any]], 
                    repetitions: int = 1) -> List[Dict[str, Any]]:
        """Run multiple benchmarks.
        
        Args:
            workload_configs: List of workload configurations
            repetitions: Number of times to repeat each configuration
            
        Returns:
            List of benchmark results
        """
        results = []
        
        for config in workload_configs:
            workload_type = config['type']
            workload_params = config.get('params', {})
            duration = config.get('duration', 10)
            cpu_affinity = config.get('cpu_affinity')
            
            for rep in range(repetitions):
                run_id = f"{workload_type}_run{rep+1}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                result = self.run_benchmark(
                    workload_type=workload_type,
                    workload_params=workload_params,
                    duration=duration,
                    cpu_affinity=cpu_affinity,
                    run_id=run_id
                )
                results.append(result)
                
                # Brief pause between runs
                time.sleep(1)
        
        return results
    
    def save_summary(self, filename: str = "benchmark_summary.json"):
        """Save summary of all runs."""
        summary = {
            'total_runs': len(self.runs),
            'runs': self.runs,
        }
        
        filepath = self.output_dir / filename
        with open(filepath, 'w') as f:
            json.dump(summary, f, indent=2)
        
        print(f"Summary saved to {filepath}")

