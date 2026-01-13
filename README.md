# Linux OS Performance & Scheduling Analysis Toolkit

A comprehensive toolkit for analyzing Linux OS performance, scheduling behavior, and system resource utilization. This toolkit collects metrics from `/proc`, `perf`, and system calls, runs configurable workloads, and provides detailed analysis and reporting.

## Features

### Metric Collection
- **CPU Usage**: Collected from `/proc/stat` and `/proc/[pid]/stat`
- **Context Switches**: System-wide and per-process context switches
- **Scheduling Latency**: Measured through process metrics
- **Page Faults**: Major and minor page faults from process statistics
- **I/O Wait**: I/O wait time from CPU statistics
- **perf Integration**: Programmatic invocation of `perf stat` for detailed metrics
- **getrusage**: Resource usage statistics via system calls

### Workload Generators
- **CPU-bound**: Tight compute loops with configurable threads and duration
- **Memory-intensive**: Large memory allocations with page fault stress
- **I/O-bound**: Sequential and random disk reads/writes

### Benchmark Runner
- Runs workloads repeatedly with controlled parameters
- CPU pinning using `taskset`
- Timestamp capture and latency/throughput calculation
- Automatic metric collection during workload execution

### Analysis & Reporting
- **Latency Percentiles**: Average, P95, and P99 calculations
- **Starvation Detection**: Identifies CPU starvation and excessive context switching
- **Throughput Analysis**: Performance degradation under constrained resources
- **Comparison Reports**: Side-by-side comparison of different workloads
- **CSV and JSON Output**: Flexible data export formats

## Project Structure

```
.
├── collector/          # Metric collection utilities
│   ├── __init__.py
│   └── metrics.py
├── workloads/          # CPU, memory, and I/O generators
│   ├── __init__.py
│   ├── cpu_workload.cpp
│   ├── memory_workload.cpp
│   ├── io_workload.cpp
│   └── workload_runner.py
├── benchmark/          # Experiment runner
│   ├── __init__.py
│   └── runner.py
├── analysis/           # Latency and throughput analysis
│   ├── __init__.py
│   └── analyzer.py
├── output/             # Results and reports (generated)
├── main.py             # Main entry point
├── Makefile            # Build configuration for C++ workloads
└── requirements.txt    # Python dependencies
```

## Requirements

### System Requirements
- Linux operating system (tested on standard distributions)
- Python 3.6+
- GCC/G++ compiler with C++11 support
- `perf` tool (optional, for detailed metrics)
- `taskset` command (for CPU pinning)

### Python Dependencies
No external Python packages required - uses only Python standard library.

### Installing perf
On Ubuntu/Debian:
```bash
sudo apt-get install linux-tools-generic
```

On RHEL/CentOS:
```bash
sudo yum install perf
```

## Building

1. Compile the C++ workload generators:
```bash
make
```

This will create executables in the `workloads/` directory:
- `workloads/cpu_workload`
- `workloads/memory_workload`
- `workloads/io_workload`

To compile individual workloads:
```bash
make cpu
make memory
make io
```

To clean build artifacts:
```bash
make clean
```

## Usage

### Running Benchmarks

Run a CPU-bound workload:
```bash
python3 main.py benchmark --workload cpu --duration 10 --threads 4
```

Run a memory-intensive workload:
```bash
python3 main.py benchmark --workload memory --duration 10 --threads 4 --memory 500M
```

Run an I/O-bound workload:
```bash
python3 main.py benchmark --workload io --duration 10 --io-mode sequential --io-operation write
```

Run with CPU affinity (pin to specific CPUs):
```bash
python3 main.py benchmark --workload cpu --duration 10 --cpu-affinity "0-3"
```

Run multiple repetitions:
```bash
python3 main.py benchmark --workload cpu --duration 10 --repetitions 5
```

### Analyzing Results

Analyze a single benchmark run:
```bash
python3 main.py analyze --file output/<run_id>_metrics.json --report analysis_report.txt
```

Compare multiple workload runs:
```bash
python3 main.py analyze --summary output/benchmark_summary.json --report comparison_report.txt
```

### Python API

You can also use the toolkit programmatically:

```python
from benchmark.runner import BenchmarkRunner
from analysis.analyzer import PerformanceAnalyzer

# Run a benchmark
runner = BenchmarkRunner(output_dir="output")
result = runner.run_benchmark(
    workload_type='cpu',
    workload_params={'num_threads': 4, 'duration': 10},
    duration=10,
    cpu_affinity='0-3'
)

# Analyze results
analyzer = PerformanceAnalyzer(output_dir="output")
analysis = analyzer.analyze_run(f"{result['run_id']}_metrics.json")
analyzer.generate_report(analysis, output_file="report.txt")
```

## Workload Parameters

### CPU Workload
- `--threads`: Number of threads (default: 4)
- `--duration`: Duration in seconds (default: 10)
- `--iterations`: Number of iterations per thread (0 = run until duration expires)

### Memory Workload
- `--threads`: Number of threads (default: 4)
- `--memory`: Memory size per thread (e.g., "100M", "1G") (default: 100M)
- `--duration`: Duration in seconds (default: 10)
- `--pages`: Number of pages per chunk (default: 1024)
- `--no-touch`: Disable page touching (default: enabled)

### I/O Workload
- `--mode`: "sequential" or "random" (default: sequential)
- `--operation`: "read" or "write" (default: write)
- `--file`: File path for I/O (default: /tmp/io_workload.dat)
- `--size`: File size (e.g., "100M") (default: 100M)
- `--block-size`: Block size for I/O (e.g., "4K") (default: 4K)
- `--duration`: Duration in seconds (default: 10)
- `--threads`: Number of threads (default: 1)

## Output Format

Metrics are stored in both JSON and CSV formats:
- `<run_id>_metrics.json`: Structured JSON format
- `<run_id>_metrics.csv`: Flattened CSV format for easy analysis

Analysis reports are generated in text format with:
- Summary statistics (mean, median, P95, P99)
- Starvation detection results
- Comparison metrics across workloads

## Limitations

- No kernel modifications required - uses standard Linux interfaces
- Requires root/sudo for some `perf` operations
- Must run on a standard Linux system with `/proc` filesystem
- CPU affinity requires `taskset` command

## Examples

### Example 1: CPU-bound Benchmark
```bash
# Run CPU workload on CPUs 0-3 for 30 seconds
python3 main.py benchmark --workload cpu --duration 30 --threads 8 --cpu-affinity "0-3"

# Analyze the results
python3 main.py analyze --file output/cpu_*_metrics.json --report cpu_analysis.txt
```

### Example 2: Memory Stress Test
```bash
# Run memory workload with 1GB per thread
python3 main.py benchmark --workload memory --duration 20 --threads 4 --memory 1G

# Compare multiple runs
python3 main.py analyze --summary output/benchmark_summary.json --report memory_comparison.txt
```

### Example 3: I/O Performance Test
```bash
# Run sequential write workload
python3 main.py benchmark --workload io --duration 15 --io-mode sequential --io-operation write

# Run random read workload
python3 main.py benchmark --workload io --duration 15 --io-mode random --io-operation read
```

## License

This project is provided as-is for educational and research purposes.

## Contributing

Contributions are welcome! Please ensure code is modular, readable, and well-documented.

## Notes

- The toolkit is designed to be non-invasive and does not modify kernel behavior
- All metrics are collected from standard Linux interfaces
- Workloads are designed to stress-test specific system components
- Analysis focuses on scheduling behavior, resource contention, and performance degradation

