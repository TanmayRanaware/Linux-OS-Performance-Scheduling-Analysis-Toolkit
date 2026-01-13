/**
 * CPU-bound workload generator.
 * Compile: g++ -std=c++11 -pthread -O2 -o cpu_workload cpu_workload.cpp
 */

#include <iostream>
#include <thread>
#include <vector>
#include <atomic>
#include <chrono>
#include <cstring>
#include <cstdlib>

std::atomic<bool> running(true);

void cpu_intensive_task(int thread_id, int iterations) {
    volatile double result = 0.0;
    int count = 0;
    
    while (running && count < iterations) {
        // Tight compute loop - floating point operations
        for (int i = 0; i < 1000; ++i) {
            result += (i * 3.14159) / (i + 1);
            result = result * 1.00001;
        }
        count++;
    }
}

void cpu_workload(int num_threads, int duration_seconds, int iterations_per_thread) {
    std::vector<std::thread> threads;
    
    std::cout << "Starting CPU workload: " << num_threads << " threads, " 
              << duration_seconds << " seconds" << std::endl;
    
    // Start worker threads
    for (int i = 0; i < num_threads; ++i) {
        threads.emplace_back(cpu_intensive_task, i, iterations_per_thread);
    }
    
    // Run for specified duration
    if (duration_seconds > 0) {
        std::this_thread::sleep_for(std::chrono::seconds(duration_seconds));
        running = false;
    }
    
    // Wait for all threads
    for (auto& t : threads) {
        t.join();
    }
    
    std::cout << "CPU workload completed" << std::endl;
}

int main(int argc, char* argv[]) {
    int num_threads = 4;
    int duration_seconds = 10;
    int iterations = 0;  // 0 = run until duration expires
    
    // Parse arguments
    for (int i = 1; i < argc; i++) {
        if (std::strcmp(argv[i], "--threads") == 0 && i + 1 < argc) {
            num_threads = std::atoi(argv[i + 1]);
            i++;
        } else if (std::strcmp(argv[i], "--duration") == 0 && i + 1 < argc) {
            duration_seconds = std::atoi(argv[i + 1]);
            i++;
        } else if (std::strcmp(argv[i], "--iterations") == 0 && i + 1 < argc) {
            iterations = std::atoi(argv[i + 1]);
            i++;
        }
    }
    
    cpu_workload(num_threads, duration_seconds, iterations);
    return 0;
}

