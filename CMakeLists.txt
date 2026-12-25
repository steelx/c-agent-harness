cmake_minimum_required(VERSION 3.21)
project(harness LANGUAGES C)
set(CMAKE_C_STANDARD 23)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_C_EXTENSIONS OFF)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)

find_package(CURL REQUIRED)
add_library(cjson STATIC third_party/cjson/cJSON.c)
target_include_directories(cjson PUBLIC third_party/cjson)

# Keep the template program for the first build. Add your modules here.
add_executable(
harness
src/main.c
src/chat.c
)
target_include_directories(harness PRIVATE include)
target_link_libraries(harness PRIVATE cjson CURL::libcurl)
target_compile_options(harness PRIVATE -Wall -Wextra -Wpedantic -Werror -Wshadow -Wstrict-prototypes)

include(CTest)
if(BUILD_TESTING)
  find_package(Python3 3.11 REQUIRED COMPONENTS Interpreter)
  foreach(check IN ITEMS chat loop guard context delegate)
    add_test(NAME ${check} COMMAND "${Python3_EXECUTABLE}"
      "${CMAKE_CURRENT_SOURCE_DIR}/lab/check.py" ${check} "$<TARGET_FILE:harness>")
    set_tests_properties(${check} PROPERTIES TIMEOUT 35)
  endforeach()
endif()
