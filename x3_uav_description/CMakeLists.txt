cmake_minimum_required(VERSION 3.8)
project(x3_uav_description)

find_package(ament_cmake REQUIRED)

install(
  DIRECTORY launch meshes rviz urdf
  DESTINATION share/${PROJECT_NAME}
)

# Lets Gazebo resolve package://x3_uav_description/... mesh paths
ament_environment_hooks("${CMAKE_CURRENT_SOURCE_DIR}/hook/${PROJECT_NAME}.dsv.in")

ament_package()
