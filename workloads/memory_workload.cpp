/**
 * Memory-intensive workload generator.
 * Compile: g++ -std=c++11 -pthread -O2 -o memory_workload memory_workload.cpp
 */

#include <iostream>
#include <thread>
#include <vector>
#include <atomic>
#include <chrono>
#include <cstring>
#include <cstdlib>
#include <cctype>
#include <sys/mman.h>
#include <unistd.h>

std::atomic<bool> running(true);

void memory_stress_task(size_t memory_size, int num_pages, bool touch_pages) {
    // Allocate memory
    size_t page_size = getpagesize();
    size_t total_size = memory_size;
    
    std::vector<char*> memory_regions;
    
    // Allocate in chunks to stress page allocation
    size_t chunk_size = page_size * num_pages;
    size_t num_chunks = total_size / chunk_size;
    if (num_chunks == 0) num_chunks = 1;
    
    for (size_t i = 0; i < num_chunks && running; ++i) {
        char* mem = (char*)mmap(nullptr, chunk_size, 
                                PROT_READ | PROT_WRITE,
                                MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
        if (mem == MAP_FAILED) {
            std::cerr << "Failed to allocate memory chunk " << i << std::endl;
            continue;
        }
        
        memory_regions.push_back(mem);
        
        // Touch pages to force page faults
        if (touch_pages) {
            for (size_t j = 0; j < chunk_size; j += page_size) {
                mem[j] = (char)(i + j);
            }
        }
    }
    
    // Continuously access memory to cause page faults
    while (running) {
        for (auto* mem : memory_regions) {
            if (!running) break;
            // Random access pattern to stress TLB
            for (size_t i = 0; i < chunk_size; i += page_size * 2) {
                volatile char val = mem[i];
                mem[i] = val + 1;
            }
        }
        std::this_thread::sleep_for(std::chrono::milliseconds(10));
    }
    
    // Cleanup
    for (auto* mem : memory_regions) {
        munmap(mem, chunk_size);
    }
}

void memory_workload(int num_threads, size_t memory_size_per_thread, 
                     int duration_seconds, int pages_per_chunk, bool touch_pages) {
    std::vector<std::thread> threads;
    
    std::cout << "Starting memory workload: " << num_threads << " threads, " 
              << memory_size_per_thread / (1024 * 1024) << " MB per thread, "
              << duration_seconds << " seconds" << std::endl;
    
    // Start worker threads
    for (int i = 0; i < num_threads; ++i) {
        threads.emplace_back(memory_stress_task, memory_size_per_thread, 
                            pages_per_chunk, touch_pages);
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
    
    std::cout << "Memory workload completed" << std::endl;
}

size_t parse_memory_size(const char* str) {
    size_t size = std::atoi(str);
    const char* unit = str + std::strlen(str) - 1;
    
    switch (*unit) {
        case 'G':
        case 'g':
            size *= 1024 * 1024 * 1024;
            break;
        case 'M':
        case 'm':
            size *= 1024 * 1024;
            break;
        case 'K':
        case 'k':
            size *= 1024;
            break;
        default:
            if (std::isdigit(*unit)) {
                size = std::atoi(str);
            }
            break;
    }
    
    return size;
}

int main(int argc, char* argv[]) {
    int num_threads = 4;
    size_t memory_size = 100 * 1024 * 1024;  // 100 MB default
    int duration_seconds = 10;
    int pages_per_chunk = 1024;
    bool touch_pages = true;
    
    // Parse arguments
    for (int i = 1; i < argc; i++) {
        if (std::strcmp(argv[i], "--threads") == 0 && i + 1 < argc) {
            num_threads = std::atoi(argv[i + 1]);
            i++;
        } else if (std::strcmp(argv[i], "--memory") == 0 && i + 1 < argc) {
            memory_size = parse_memory_size(argv[i + 1]);
            i++;
        } else if (std::strcmp(argv[i], "--duration") == 0 && i + 1 < argc) {
            duration_seconds = std::atoi(argv[i + 1]);
            i++;
        } else if (std::strcmp(argv[i], "--pages") == 0 && i + 1 < argc) {
            pages_per_chunk = std::atoi(argv[i + 1]);
            i++;
        } else if (std::strcmp(argv[i], "--no-touch") == 0) {
            touch_pages = false;
        }
    }
    
    memory_workload(num_threads, memory_size, duration_seconds, pages_per_chunk, touch_pages);
    return 0;
}

