#!/bin/bash
# Build script for Linux OS Performance & Scheduling Analysis Toolkit

set -e

echo "Building workload generators..."

# Check if make is available
if command -v make &> /dev/null; then
    make clean
    make
else
    echo "Make not found, compiling directly with g++..."
    
    # Compile CPU workload
    g++ -std=c++11 -pthread -O2 -Wall -o workloads/cpu_workload workloads/cpu_workload.cpp
    
    # Compile memory workload
    g++ -std=c++11 -pthread -O2 -Wall -o workloads/memory_workload workloads/memory_workload.cpp
    
    # Compile I/O workload
    g++ -std=c++11 -pthread -O2 -Wall -o workloads/io_workload workloads/io_workload.cpp
fi

echo "Build complete!"
echo "Executables created in workloads/ directory:"
ls -lh workloads/*_workload 2>/dev/null || echo "No executables found - check for compilation errors"

