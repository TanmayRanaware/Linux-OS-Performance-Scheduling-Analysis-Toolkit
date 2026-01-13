/**
 * I/O-bound workload generator.
 * Compile: g++ -std=c++11 -pthread -O2 -o io_workload io_workload.cpp
 */

#include <iostream>
#include <thread>
#include <vector>
#include <atomic>
#include <chrono>
#include <cstring>
#include <cstdlib>
#include <fstream>
#include <random>
#include <unistd.h>
#include <sys/stat.h>
#include <fcntl.h>

std::atomic<bool> running(true);

void sequential_write_task(const std::string& filename, size_t file_size, 
                          size_t block_size, int duration_seconds) {
    std::ofstream file(filename, std::ios::binary | std::ios::app);
    if (!file.is_open()) {
        std::cerr << "Failed to open file: " << filename << std::endl;
        return;
    }
    
    std::vector<char> buffer(block_size, 'X');
    size_t written = 0;
    auto start = std::chrono::steady_clock::now();
    
    while (running) {
        auto now = std::chrono::steady_clock::now();
        auto elapsed = std::chrono::duration_cast<std::chrono::seconds>(now - start).count();
        
        if (duration_seconds > 0 && elapsed >= duration_seconds) {
            break;
        }
        
        if (file_size > 0 && written >= file_size) {
            file.seekp(0);
            written = 0;
        }
        
        file.write(buffer.data(), block_size);
        file.flush();
        written += block_size;
    }
    
    file.close();
}

void sequential_read_task(const std::string& filename, size_t block_size, 
                         int duration_seconds) {
    std::ifstream file(filename, std::ios::binary);
    if (!file.is_open()) {
        std::cerr << "Failed to open file: " << filename << std::endl;
        return;
    }
    
    std::vector<char> buffer(block_size);
    auto start = std::chrono::steady_clock::now();
    
    while (running) {
        auto now = std::chrono::steady_clock::now();
        auto elapsed = std::chrono::duration_cast<std::chrono::seconds>(now - start).count();
        
        if (duration_seconds > 0 && elapsed >= duration_seconds) {
            break;
        }
        
        if (!file.read(buffer.data(), block_size)) {
            file.clear();
            file.seekg(0);
        }
    }
    
    file.close();
}

void random_write_task(const std::string& filename, size_t file_size, 
                      size_t block_size, int duration_seconds) {
    int fd = open(filename.c_str(), O_WRONLY | O_CREAT, 0644);
    if (fd < 0) {
        std::cerr << "Failed to open file: " << filename << std::endl;
        return;
    }
    
    if (file_size == 0) {
        file_size = 100 * 1024 * 1024;  // Default 100 MB
    }
    
    // Pre-allocate file
    ftruncate(fd, file_size);
    
    std::vector<char> buffer(block_size, 'Y');
    std::random_device rd;
    std::mt19937 gen(rd());
    std::uniform_int_distribution<size_t> dis(0, file_size - block_size);
    
    auto start = std::chrono::steady_clock::now();
    
    while (running) {
        auto now = std::chrono::steady_clock::now();
        auto elapsed = std::chrono::duration_cast<std::chrono::seconds>(now - start).count();
        
        if (duration_seconds > 0 && elapsed >= duration_seconds) {
            break;
        }
        
        size_t offset = dis(gen);
        lseek(fd, offset, SEEK_SET);
        write(fd, buffer.data(), block_size);
        fsync(fd);
    }
    
    close(fd);
}

void random_read_task(const std::string& filename, size_t file_size, 
                     size_t block_size, int duration_seconds) {
    int fd = open(filename.c_str(), O_RDONLY);
    if (fd < 0) {
        std::cerr << "Failed to open file: " << filename << std::endl;
        return;
    }
    
    struct stat st;
    fstat(fd, &st);
    if (file_size == 0) {
        file_size = st.st_size;
    }
    if (file_size == 0) {
        file_size = 100 * 1024 * 1024;
    }
    
    std::vector<char> buffer(block_size);
    std::random_device rd;
    std::mt19937 gen(rd());
    std::uniform_int_distribution<size_t> dis(0, file_size - block_size);
    
    auto start = std::chrono::steady_clock::now();
    
    while (running) {
        auto now = std::chrono::steady_clock::now();
        auto elapsed = std::chrono::duration_cast<std::chrono::seconds>(now - start).count();
        
        if (duration_seconds > 0 && elapsed >= duration_seconds) {
            break;
        }
        
        size_t offset = dis(gen);
        lseek(fd, offset, SEEK_SET);
        read(fd, buffer.data(), block_size);
    }
    
    close(fd);
}

size_t parse_size(const char* str) {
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
    }
    
    return size;
}

int main(int argc, char* argv[]) {
    std::string mode = "sequential";
    std::string operation = "write";
    std::string filename = "/tmp/io_workload.dat";
    size_t file_size = 100 * 1024 * 1024;  // 100 MB
    size_t block_size = 4096;
    int duration_seconds = 10;
    int num_threads = 1;
    
    // Parse arguments
    for (int i = 1; i < argc; i++) {
        if (std::strcmp(argv[i], "--mode") == 0 && i + 1 < argc) {
            mode = argv[i + 1];
            i++;
        } else if (std::strcmp(argv[i], "--operation") == 0 && i + 1 < argc) {
            operation = argv[i + 1];
            i++;
        } else if (std::strcmp(argv[i], "--file") == 0 && i + 1 < argc) {
            filename = argv[i + 1];
            i++;
        } else if (std::strcmp(argv[i], "--size") == 0 && i + 1 < argc) {
            file_size = parse_size(argv[i + 1]);
            i++;
        } else if (std::strcmp(argv[i], "--block-size") == 0 && i + 1 < argc) {
            block_size = parse_size(argv[i + 1]);
            i++;
        } else if (std::strcmp(argv[i], "--duration") == 0 && i + 1 < argc) {
            duration_seconds = std::atoi(argv[i + 1]);
            i++;
        } else if (std::strcmp(argv[i], "--threads") == 0 && i + 1 < argc) {
            num_threads = std::atoi(argv[i + 1]);
            i++;
        }
    }
    
    // Create unique filename per thread
    std::vector<std::thread> threads;
    
    std::cout << "Starting I/O workload: " << mode << " " << operation 
              << ", " << num_threads << " threads, " << duration_seconds << " seconds" << std::endl;
    
    for (int i = 0; i < num_threads; ++i) {
        std::string thread_filename = filename;
        if (num_threads > 1) {
            thread_filename += "." + std::to_string(i);
        }
        
        if (mode == "sequential") {
            if (operation == "write") {
                threads.emplace_back(sequential_write_task, thread_filename, 
                                   file_size, block_size, duration_seconds);
            } else {
                threads.emplace_back(sequential_read_task, thread_filename, 
                                   block_size, duration_seconds);
            }
        } else {  // random
            if (operation == "write") {
                threads.emplace_back(random_write_task, thread_filename, 
                                   file_size, block_size, duration_seconds);
            } else {
                threads.emplace_back(random_read_task, thread_filename, 
                                   file_size, block_size, duration_seconds);
            }
        }
    }
    
    // Wait for all threads
    for (auto& t : threads) {
        t.join();
    }
    
    std::cout << "I/O workload completed" << std::endl;
    return 0;
}

