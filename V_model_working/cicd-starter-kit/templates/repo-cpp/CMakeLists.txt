cmake_minimum_required(VERSION 3.20)
project(npu_ring CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

add_library(npu_ring src/ring.cpp)
target_include_directories(npu_ring PUBLIC src)

option(NPU_COVERAGE "build with gcov" ON)
if(NPU_COVERAGE)
  target_compile_options(npu_ring PRIVATE --coverage -O0 -g)
  target_link_options(npu_ring PUBLIC --coverage)
endif()

# GoogleTest ghim phiên bản. Image CI hiện chưa có libgtest, nên CMake tải về lúc build.
include(FetchContent)
FetchContent_Declare(googletest
  URL https://github.com/google/googletest/archive/refs/tags/v1.15.2.tar.gz
  URL_HASH SHA256=7b42b4d6ed48810c5362c265a17faebe90dc2373c885e5216439d37927f02926)
set(INSTALL_GTEST OFF CACHE BOOL "" FORCE)
FetchContent_MakeAvailable(googletest)

enable_testing()
add_executable(ut_ring tests/unit/test_ring.cpp)
target_link_libraries(ut_ring npu_ring GTest::gtest_main)
add_test(NAME ut_ring COMMAND ut_ring)
