cmake_minimum_required(VERSION 3.20)
project(boost_consumer LANGUAGES CXX)

find_package(Boost ${BOOST_TEST_VERSION} EXACT CONFIG REQUIRED COMPONENTS filesystem mp11)

add_executable(boost_smoke main.cpp)
target_compile_features(boost_smoke PRIVATE cxx_std_17)
target_link_libraries(boost_smoke PRIVATE Boost::filesystem Boost::mp11)
