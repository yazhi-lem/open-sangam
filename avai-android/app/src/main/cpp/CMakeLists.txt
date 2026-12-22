# libavai_llama.so — the on-device அவை model: llama.cpp linked statically
# behind one small JNI file. See avai-android/README.md § On-device model.
cmake_minimum_required(VERSION 3.22.1)
project(avai_llama LANGUAGES C CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
# llama.cpp is linked statically into a shared library.
set(CMAKE_POSITION_INDEPENDENT_CODE ON)

# llama.cpp, pinned by tag and hash. For an air-gapped build, unpack the same
# tarball and pass -PllamaCppDir=/path/to/llama.cpp-1.2.0 (Gradle forwards it
# as LLAMA_CPP_DIR); nothing is then fetched.
set(LLAMA_CPP_DIR "" CACHE PATH "Local llama.cpp source tree (skips the download)")

# Only the library: no server, tools, tests, examples, HTTPS or shared libs.
set(BUILD_SHARED_LIBS OFF CACHE BOOL "" FORCE)
set(LLAMA_BUILD_COMMON OFF CACHE BOOL "" FORCE)
set(LLAMA_BUILD_TESTS OFF CACHE BOOL "" FORCE)
set(LLAMA_BUILD_TOOLS OFF CACHE BOOL "" FORCE)
set(LLAMA_BUILD_EXAMPLES OFF CACHE BOOL "" FORCE)
set(LLAMA_BUILD_SERVER OFF CACHE BOOL "" FORCE)
set(LLAMA_BUILD_APP OFF CACHE BOOL "" FORCE)
set(LLAMA_OPENSSL OFF CACHE BOOL "" FORCE)
set(GGML_OPENMP OFF CACHE BOOL "" FORCE)
set(GGML_NATIVE OFF CACHE BOOL "" FORCE)

# Debug APKs too: an unoptimised llama.cpp is ten times slower and useless for review.
add_compile_options(-O3 -DNDEBUG)

if (LLAMA_CPP_DIR)
    add_subdirectory(${LLAMA_CPP_DIR} llama.cpp)
else()
    include(FetchContent)
    FetchContent_Declare(
        llama_cpp
        URL https://github.com/ggml-org/llama.cpp/archive/refs/tags/v1.2.0.tar.gz
        URL_HASH SHA256=37b7738ab4410424bc0534720c39b9cfd0157f2ee99f971b2428f512c386f895
    )
    FetchContent_MakeAvailable(llama_cpp)
endif()

add_library(avai_llama SHARED avai_llama.cpp)
# llama_batch_get_one / llama_decode are deprecated in 1.2 in favour of the
# extended batch API; they still work and keep this file short.
target_compile_options(avai_llama PRIVATE -Wno-deprecated-declarations)
target_link_libraries(avai_llama PRIVATE llama android log)
