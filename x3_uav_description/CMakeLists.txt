cmake_minimum_required(VERSION 3.8)
project(x3_uav_description)

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

# find dependencies
find_package(ament_cmake REQUIRED)

install (
  DIRECTORY launch meshes rviz urdf
  DESTINATION share/${PROJECT_NAME}
)


# # --- Env hook: add this package's share dir to Ignition search paths ---
# # Generates install/<pkg>/share/<pkg>/ament_cmake_environment_hooks/ign_resource_path.dsv
# configure_file(
#   env/ign_resource_path.dsv.in
#   ${CMAKE_CURRENT_BINARY_DIR}/ament_cmake_environment_hooks/ign_resource_path.dsv
#   @ONLY
# )
# ament_environment_hooks(
#   ${CMAKE_CURRENT_BINARY_DIR}/ament_cmake_environment_hooks/ign_resource_path.dsv
# )

ament_environment_hooks(
     "${CMAKE_CURRENT_SOURCE_DIR}/env/ign_resource_path.dsv.in"
   )

ament_package()
