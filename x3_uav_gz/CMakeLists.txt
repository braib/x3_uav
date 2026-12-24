cmake_minimum_required(VERSION 3.8)
project(x3_uav_gz)

find_package(ament_cmake REQUIRED)

install(
  DIRECTORY launch worlds
  DESTINATION share/${PROJECT_NAME}
)

install(
  PROGRAMS scripts/position_hold.py
  DESTINATION lib/${PROJECT_NAME}
)

ament_package()
