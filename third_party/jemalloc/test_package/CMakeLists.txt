cmake_minimum_required(VERSION 3.20)
project(jemalloc_consumer LANGUAGES CXX)

find_package(jemalloc CONFIG REQUIRED)

add_executable(jemalloc_smoke main.cpp)
target_compile_features(jemalloc_smoke PRIVATE cxx_std_11)
target_link_libraries(jemalloc_smoke PRIVATE jemalloc::jemalloc)
