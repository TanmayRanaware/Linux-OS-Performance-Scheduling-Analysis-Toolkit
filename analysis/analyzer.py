"""Performance analysis and reporting tools."""

import json
import statistics
from pathlib import Path
from typing import Dict, List, Any, Optional
import csv
from collections import defaultdict


class PerformanceAnalyzer:
    """Analyzes performance metrics and generates reports."""
    
    def __init__(self, output_dir: str = "output"):
        """Initialize analyzer.
        
        Args:
            output_dir: Directory containing metric files
        """
        self.output_dir = Path(output_dir)
    
    def load_metrics(self, json_file: str) -> List[Dict[str, Any]]:
        """Load metrics from JSON file."""
        filepath = self.output_dir / json_file
        with open(filepath, 'r') as f:
            return json.load(f)
    
    def calculate_latency_metrics(self, timestamps: List[float], 
                                  metric_values: List[float]) -> Dict[str, float]:
        """Calculate latency percentiles and statistics.
        
        Args:
            timestamps: List of timestamps
            metric_values: List of metric values
            
        Returns:
            Dictionary with latency statistics
        """
        if not metric_values:
            return {}
        
        sorted_values = sorted(metric_values)
        n = len(sorted_values)
        
        metrics = {
            'min': sorted_values[0],
            'max': sorted_values[-1],
            'mean': statistics.mean(sorted_values),
            'median': statistics.median(sorted_values),
        }
        
        if n > 1:
            metrics['stdev'] = statistics.stdev(sorted_values)
            # P95 (95th percentile)
            p95_idx = int(n * 0.95)
            if p95_idx >= n:
                p95_idx = n - 1
            metrics['p95'] = sorted_values[p95_idx]
            
            # P99 (99th percentile)
            p99_idx = int(n * 0.99)
            if p99_idx >= n:
                p99_idx = n - 1
            metrics['p99'] = sorted_values[p99_idx]
        else:
            metrics['stdev'] = 0.0
            metrics['p95'] = sorted_values[0]
            metrics['p99'] = sorted_values[0]
        
        return metrics
    
    def extract_scheduling_metrics(self, metrics: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Extract scheduling-related metrics from collected data."""
        scheduling_data = {
            'context_switches': [],
            'voluntary_switches': [],
            'involuntary_switches': [],
            'cpu_usage': [],
            'iowait': [],
            'page_faults': [],
            'timestamps': [],
        }
        
        for metric_entry in metrics:
            timestamp = metric_entry.get('timestamp', 0)
            scheduling_data['timestamps'].append(timestamp)
            
            # System context switches
            if 'system' in metric_entry:
                sys_metrics = metric_entry['system']
                if 'context_switches' in sys_metrics:
                    scheduling_data['context_switches'].append(
                        sys_metrics['context_switches'].get('ctxt', 0)
                    )
                
                # CPU usage and I/O wait
                if 'cpu_stat' in sys_metrics:
                    cpu_stat = sys_metrics['cpu_stat']
                    total = (cpu_stat.get('user', 0) + cpu_stat.get('nice', 0) +
                            cpu_stat.get('system', 0) + cpu_stat.get('idle', 0) +
                            cpu_stat.get('iowait', 0))
                    if total > 0:
                        cpu_usage = 100.0 * (total - cpu_stat.get('idle', 0)) / total
                        scheduling_data['cpu_usage'].append(cpu_usage)
                        iowait = 100.0 * cpu_stat.get('iowait', 0) / total
                        scheduling_data['iowait'].append(iowait)
            
            # Process metrics
            if 'process' in metric_entry:
                proc_metrics = metric_entry['process']
                if 'proc_stat' in proc_metrics:
                    proc_stat = proc_metrics['proc_stat']
                    
                    # Context switches
                    if 'voluntary_ctxt_switches' in proc_stat:
                        scheduling_data['voluntary_switches'].append(
                            proc_stat['voluntary_ctxt_switches']
                        )
                    if 'involuntary_ctxt_switches' in proc_stat:
                        scheduling_data['involuntary_switches'].append(
                            proc_stat['involuntary_ctxt_switches']
                        )
                    
                    # Page faults
                    minflt = proc_stat.get('minflt', 0)
                    majflt = proc_stat.get('majflt', 0)
                    scheduling_data['page_faults'].append(minflt + majflt)
        
        return scheduling_data
    
    def detect_starvation(self, scheduling_data: Dict[str, Any], 
                         threshold: float = 0.1) -> Dict[str, Any]:
        """Detect CPU starvation based on scheduling metrics.
        
        Args:
            scheduling_data: Extracted scheduling metrics
            threshold: Threshold for detecting starvation
            
        Returns:
            Dictionary with starvation detection results
        """
        detection = {
            'starvation_detected': False,
            'indicators': [],
            'severity': 'none',
        }
        
        # Check for low CPU usage despite high context switches
        if scheduling_data['cpu_usage'] and scheduling_data['context_switches']:
            avg_cpu = statistics.mean(scheduling_data['cpu_usage'])
            if avg_cpu < threshold * 100:
                detection['indicators'].append(f'Low CPU usage: {avg_cpu:.2f}%')
                detection['starvation_detected'] = True
        
        # Check for excessive context switches relative to CPU usage
        if (len(scheduling_data['context_switches']) > 1 and 
            scheduling_data['cpu_usage']):
            cswitch_diff = scheduling_data['context_switches'][-1] - scheduling_data['context_switches'][0]
            avg_cpu = statistics.mean(scheduling_data['cpu_usage'])
            
            if cswitch_diff > 10000 and avg_cpu < 50:  # High switches, low CPU
                detection['indicators'].append(
                    f'Excessive context switches: {cswitch_diff} with low CPU usage'
                )
                detection['starvation_detected'] = True
        
        # Determine severity
        if detection['starvation_detected']:
            num_indicators = len(detection['indicators'])
            if num_indicators >= 2:
                detection['severity'] = 'high'
            elif num_indicators == 1:
                detection['severity'] = 'medium'
        
        return detection
    
    def analyze_run(self, json_file: str) -> Dict[str, Any]:
        """Analyze a single benchmark run.
        
        Args:
            json_file: JSON file containing metrics
            
        Returns:
            Analysis results
        """
        metrics = self.load_metrics(json_file)
        
        # Extract scheduling metrics
        scheduling_data = self.extract_scheduling_metrics(metrics)
        
        # Calculate statistics
        analysis = {
            'file': json_file,
            'num_samples': len(metrics),
            'scheduling_metrics': {},
            'starvation_detection': {},
        }
        
        # Calculate latency metrics for different metrics
        if scheduling_data['cpu_usage']:
            analysis['scheduling_metrics']['cpu_usage'] = self.calculate_latency_metrics(
                scheduling_data['timestamps'],
                scheduling_data['cpu_usage']
            )
        
        if scheduling_data['iowait']:
            analysis['scheduling_metrics']['iowait'] = self.calculate_latency_metrics(
                scheduling_data['timestamps'],
                scheduling_data['iowait']
            )
        
        if scheduling_data['context_switches']:
            # Calculate context switch rate (difference between samples)
            if len(scheduling_data['context_switches']) > 1:
                cswitch_rates = []
                for i in range(1, len(scheduling_data['context_switches'])):
                    rate = scheduling_data['context_switches'][i] - scheduling_data['context_switches'][i-1]
                    cswitch_rates.append(rate)
                
                if cswitch_rates:
                    analysis['scheduling_metrics']['context_switch_rate'] = self.calculate_latency_metrics(
                        scheduling_data['timestamps'][1:],
                        cswitch_rates
                    )
        
        if scheduling_data['page_faults']:
            analysis['scheduling_metrics']['page_faults'] = self.calculate_latency_metrics(
                scheduling_data['timestamps'],
                scheduling_data['page_faults']
            )
        
        # Detect starvation
        analysis['starvation_detection'] = self.detect_starvation(scheduling_data)
        
        return analysis
    
    def compare_workloads(self, summary_file: str) -> Dict[str, Any]:
        """Compare multiple workload runs.
        
        Args:
            summary_file: JSON file containing benchmark summary
            
        Returns:
            Comparison analysis
        """
        filepath = self.output_dir / summary_file
        with open(filepath, 'r') as f:
            summary = json.load(f)
        
        # Group runs by workload type
        workload_groups = defaultdict(list)
        for run in summary.get('runs', []):
            workload_type = run.get('workload_type', 'unknown')
            workload_groups[workload_type].append(run)
        
        comparison = {
            'total_runs': len(summary.get('runs', [])),
            'workload_types': list(workload_groups.keys()),
            'comparisons': {},
        }
        
        # Analyze each workload type
        for workload_type, runs in workload_groups.items():
            durations = [r.get('duration', 0) for r in runs]
            
            comparison['comparisons'][workload_type] = {
                'num_runs': len(runs),
                'avg_duration': statistics.mean(durations) if durations else 0,
                'min_duration': min(durations) if durations else 0,
                'max_duration': max(durations) if durations else 0,
            }
            
            # Analyze metrics for each run
            metrics_analysis = []
            for run in runs:
                run_id = run.get('run_id', 'unknown')
                json_file = f"{run_id}_metrics.json"
                
                if (self.output_dir / json_file).exists():
                    analysis = self.analyze_run(json_file)
                    metrics_analysis.append(analysis)
            
            if metrics_analysis:
                # Aggregate metrics
                if metrics_analysis[0].get('scheduling_metrics'):
                    comparison['comparisons'][workload_type]['metrics_analysis'] = metrics_analysis
        
        return comparison
    
    def generate_report(self, analysis_results: Dict[str, Any], 
                       output_file: str = "analysis_report.txt"):
        """Generate a human-readable report.
        
        Args:
            analysis_results: Results from analyze_run or compare_workloads
            output_file: Output filename
        """
        filepath = self.output_dir / output_file
        with open(filepath, 'w') as f:
            f.write("=" * 80 + "\n")
            f.write("Performance Analysis Report\n")
            f.write("=" * 80 + "\n\n")
            
            if 'file' in analysis_results:
                # Single run analysis
                f.write(f"File: {analysis_results['file']}\n")
                f.write(f"Number of samples: {analysis_results['num_samples']}\n\n")
                
                # Scheduling metrics
                if 'scheduling_metrics' in analysis_results:
                    f.write("Scheduling Metrics:\n")
                    f.write("-" * 80 + "\n")
                    for metric_name, stats in analysis_results['scheduling_metrics'].items():
                        f.write(f"\n{metric_name}:\n")
                        for stat_name, value in stats.items():
                            f.write(f"  {stat_name}: {value:.2f}\n")
                
                # Starvation detection
                if 'starvation_detection' in analysis_results:
                    f.write("\nStarvation Detection:\n")
                    f.write("-" * 80 + "\n")
                    detection = analysis_results['starvation_detection']
                    f.write(f"Detected: {detection.get('starvation_detected', False)}\n")
                    f.write(f"Severity: {detection.get('severity', 'none')}\n")
                    if detection.get('indicators'):
                        f.write("Indicators:\n")
                        for indicator in detection['indicators']:
                            f.write(f"  - {indicator}\n")
            
            elif 'comparisons' in analysis_results:
                # Comparison analysis
                f.write(f"Total runs: {analysis_results['total_runs']}\n")
                f.write(f"Workload types: {', '.join(analysis_results['workload_types'])}\n\n")
                
                f.write("Workload Comparisons:\n")
                f.write("-" * 80 + "\n")
                for workload_type, comp in analysis_results['comparisons'].items():
                    f.write(f"\n{workload_type}:\n")
                    f.write(f"  Number of runs: {comp['num_runs']}\n")
                    f.write(f"  Average duration: {comp['avg_duration']:.2f}s\n")
                    f.write(f"  Min duration: {comp['min_duration']:.2f}s\n")
                    f.write(f"  Max duration: {comp['max_duration']:.2f}s\n")
        
        print(f"Report generated: {filepath}")

