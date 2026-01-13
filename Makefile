# Makefile for compiling C++ workload generators

CXX = g++
CXXFLAGS = -std=c++11 -pthread -O2 -Wall
WORKLOADS_DIR = workloads
OUTPUT_DIR = $(WORKLOADS_DIR)

.PHONY: all clean cpu memory io

all: cpu memory io

cpu: $(OUTPUT_DIR)/cpu_workload

memory: $(OUTPUT_DIR)/memory_workload

io: $(OUTPUT_DIR)/io_workload

$(OUTPUT_DIR)/cpu_workload: $(WORKLOADS_DIR)/cpu_workload.cpp
	$(CXX) $(CXXFLAGS) -o $@ $<

$(OUTPUT_DIR)/memory_workload: $(WORKLOADS_DIR)/memory_workload.cpp
	$(CXX) $(CXXFLAGS) -o $@ $<

$(OUTPUT_DIR)/io_workload: $(WORKLOADS_DIR)/io_workload.cpp
	$(CXX) $(CXXFLAGS) -o $@ $<

clean:
	rm -f $(OUTPUT_DIR)/cpu_workload $(OUTPUT_DIR)/memory_workload $(OUTPUT_DIR)/io_workload

