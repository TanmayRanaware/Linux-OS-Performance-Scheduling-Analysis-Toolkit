#!/usr/bin/env python3
"""Main entry point for the Linux OS Performance & Scheduling Analysis Toolkit."""

import argparse
import sys
import json
from pathlib import Path

from benchmark.runner import BenchmarkRunner
from analysis.analyzer import PerformanceAnalyzer


def main():
    """Main function to run benchmarks and analysis."""
    parser = argparse.ArgumentParser(
        description='Linux OS Performance & Scheduling Analysis Toolkit'
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Command to execute')
    
    # Benchmark command
    bench_parser = subparsers.add_parser('benchmark', help='Run benchmarks')
    bench_parser.add_argument('--workload', choices=['cpu', 'memory', 'io'], 
                             required=True, help='Workload type')
    bench_parser.add_argument('--duration', type=int, default=10,
                             help='Duration in seconds (default: 10)')
    bench_parser.add_argument('--threads', type=int, default=4,
                             help='Number of threads (default: 4)')
    bench_parser.add_argument('--cpu-affinity', type=str,
                             help='CPU affinity mask (e.g., "0-3")')
    bench_parser.add_argument('--memory', type=str, default='100M',
                             help='Memory size for memory workload (default: 100M)')
    bench_parser.add_argument('--io-mode', choices=['sequential', 'random'],
                             default='sequential', help='I/O mode (default: sequential)')
    bench_parser.add_argument('--io-operation', choices=['read', 'write'],
                             default='write', help='I/O operation (default: write)')
    bench_parser.add_argument('--repetitions', type=int, default=1,
                             help='Number of repetitions (default: 1)')
    bench_parser.add_argument('--output-dir', type=str, default='output',
                             help='Output directory (default: output)')
    
    # Analyze command
    analyze_parser = subparsers.add_parser('analyze', help='Analyze benchmark results')
    analyze_parser.add_argument('--file', type=str,
                               help='Metric JSON file to analyze')
    analyze_parser.add_argument('--summary', type=str,
                               help='Benchmark summary JSON file to compare')
    analyze_parser.add_argument('--output-dir', type=str, default='output',
                               help='Output directory (default: output)')
    analyze_parser.add_argument('--report', type=str,
                               help='Report output filename')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return 1
    
    if args.command == 'benchmark':
        runner = BenchmarkRunner(output_dir=args.output_dir)
        
        # Prepare workload parameters
        workload_params = {
            'num_threads': args.threads,
            'duration': args.duration,
        }
        
        if args.workload == 'memory':
            workload_params['memory_size'] = args.memory
        elif args.workload == 'io':
            workload_params['mode'] = args.io_mode
            workload_params['operation'] = args.io_operation
        
        # Run benchmark(s)
        if args.repetitions == 1:
            result = runner.run_benchmark(
                workload_type=args.workload,
                workload_params=workload_params,
                duration=args.duration,
                cpu_affinity=args.cpu_affinity
            )
            print(f"\nBenchmark completed: {result['run_id']}")
        else:
            configs = [{
                'type': args.workload,
                'params': workload_params,
                'duration': args.duration,
                'cpu_affinity': args.cpu_affinity,
            }]
            results = runner.run_multiple(configs, repetitions=args.repetitions)
            runner.save_summary()
            print(f"\nCompleted {len(results)} benchmark runs")
        
        return 0
    
    elif args.command == 'analyze':
        analyzer = PerformanceAnalyzer(output_dir=args.output_dir)
        
        if args.file:
            # Analyze single file
            analysis = analyzer.analyze_run(args.file)
            report_file = args.report or 'analysis_report.txt'
            analyzer.generate_report(analysis, output_file=report_file)
            print(f"\nAnalysis completed. Report: {report_file}")
            
        elif args.summary:
            # Compare workloads
            comparison = analyzer.compare_workloads(args.summary)
            report_file = args.report or 'comparison_report.txt'
            analyzer.generate_report(comparison, output_file=report_file)
            print(f"\nComparison completed. Report: {report_file}")
        else:
            analyze_parser.print_help()
            return 1
        
        return 0
    
    return 0


if __name__ == '__main__':
    sys.exit(main())

