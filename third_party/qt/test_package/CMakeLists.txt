cmake_minimum_required(VERSION 3.25)
project(qt_consumer LANGUAGES CXX)

find_package(Qt6 ${QT_TEST_VERSION} EXACT CONFIG REQUIRED
    COMPONENTS Core Gui Widgets Network Qml Quick Svg Multimedia
)

qt_standard_project_setup(REQUIRES 6.5)
qt_add_executable(qt_smoke main.cpp)
qt_add_resources(qt_smoke smoke_assets PREFIX "/offline-qt" FILES message.txt)
qt_add_qml_module(qt_smoke URI OfflineQt.Smoke QML_FILES SmokeItem.qml)
qt_import_plugins(qt_smoke INCLUDE Qt6::QOffscreenIntegrationPlugin)
target_compile_definitions(qt_smoke PRIVATE QT_TEST_DEBUG_BUILD=$<CONFIG:Debug>)
target_link_libraries(qt_smoke PRIVATE
    Qt6::Core Qt6::Gui Qt6::Widgets Qt6::Network
    Qt6::Qml Qt6::Quick Qt6::Svg Qt6::Multimedia
)
