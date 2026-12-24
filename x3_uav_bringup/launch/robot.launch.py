"""Fly one X3 drone in Gazebo Sim.

    ros2 launch x3_uav_bringup robot.launch.py
    ros2 launch x3_uav_bringup robot.launch.py gz_gui:=false     # no Gazebo window
"""

import shutil
import subprocess

from launch import LaunchDescription
from launch.actions import (DeclareLaunchArgument, IncludeLaunchDescription,
                            SetEnvironmentVariable)
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution, PythonExpression
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


# passed on to the spawn launch file
SPAWN_ARGUMENTS = ['robot_name', 'spawn_x', 'spawn_y', 'spawn_z', 'spawn_roll',
                   'spawn_pitch', 'spawn_yaw', 'use_camera']


def nvidia_gpu_ready():
    """True when an NVIDIA GPU and its driver work (nvidia-smi runs without error)."""
    if shutil.which('nvidia-smi') is None:
        return False
    try:
        return subprocess.run(['nvidia-smi', '-L'], capture_output=True,
                              timeout=5).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def generate_launch_description():
    # ================================================================ launch arguments
    true_false = ['true', 'false']
    gz_gui = LaunchConfiguration('gz_gui')
    gz_headless_rendering = LaunchConfiguration('gz_headless_rendering')
    gz_paused = LaunchConfiguration('gz_paused')
    gz_verbose = LaunchConfiguration('gz_verbose')
    world = LaunchConfiguration('world')

    arguments = [
        DeclareLaunchArgument('robot_name', default_value='',
                              description='namespace and frame prefix (empty: none)'),
        DeclareLaunchArgument('spawn_x', default_value='0.0',
                              description='spawn x (m)'),
        DeclareLaunchArgument('spawn_y', default_value='0.0',
                              description='spawn y (m)'),
        DeclareLaunchArgument('spawn_z', default_value='0.06',
                              description='spawn height (m)'),
        DeclareLaunchArgument('spawn_roll', default_value='0.0',
                              description='spawn roll (rad)'),
        DeclareLaunchArgument('spawn_pitch', default_value='0.0',
                              description='spawn pitch (rad)'),
        DeclareLaunchArgument('spawn_yaw', default_value='0.0',
                              description='spawn yaw (rad)'),
        DeclareLaunchArgument('use_camera', default_value='true', choices=true_false,
                              description='simulate the two depth cameras'),
        DeclareLaunchArgument('use_rviz', default_value='true', choices=true_false,
                              description='RViz'),
        # Gazebo
        DeclareLaunchArgument('gz_gui', default_value='true', choices=true_false,
                              description='Gazebo window (false: server only, -s)'),
        DeclareLaunchArgument('gz_headless_rendering', default_value='false', choices=true_false,
                              description='render sensors with no display, e.g. over SSH'),
        DeclareLaunchArgument('gz_paused', default_value='false', choices=true_false,
                              description='start paused'),
        DeclareLaunchArgument('gz_verbose', default_value='1', choices=['0', '1', '2', '3', '4'],
                              description='Gazebo log level: 0 none ... 4 debug'),
        DeclareLaunchArgument('world', default_value='empty_world.world',
                              description='world file in x3_uav_gz/worlds, or a full path'),
    ]

    # Gazebo renders on the NVIDIA GPU when there is one (PRIME offload)
    environment = []
    if nvidia_gpu_ready():
        environment = [
            SetEnvironmentVariable('__NV_PRIME_RENDER_OFFLOAD', '1'),
            SetEnvironmentVariable('__GLX_VENDOR_LIBRARY_NAME', 'nvidia')]

    # ================================================================ Gazebo
    # -r: run at once; -s (gz_gui false): server only, no window
    gz_sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(PathJoinSubstitution(
            [FindPackageShare('ros_gz_sim'), 'launch', 'gz_sim.launch.py'])),
        launch_arguments={
            'gz_args': [
                PathJoinSubstitution([FindPackageShare('x3_uav_gz'), 'worlds', world]),
                ' -v ', gz_verbose,
                PythonExpression(["'' if '", gz_paused, "' == 'true' else ' -r'"]),
                PythonExpression(["'' if '", gz_gui, "' == 'true' else ' -s'"]),
                PythonExpression(["' --headless-rendering' if '", gz_headless_rendering,
                                  "' == 'true' else ''"]),
            ],
            'on_exit_shutdown': 'true',
        }.items())

    clock_bridge = Node(
        package='ros_gz_bridge', executable='parameter_bridge', name='clock_bridge',
        output='screen', arguments=['/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock'])

    # ================================================================ robots
    robots = [IncludeLaunchDescription(
        PythonLaunchDescriptionSource(PathJoinSubstitution(
            [FindPackageShare('x3_uav_gz'), 'launch', 'spawn_x3_uav.launch.py'])),
        launch_arguments={name: LaunchConfiguration(name) for name in SPAWN_ARGUMENTS}.items())]

    rviz = Node(
        package='rviz2', executable='rviz2', name='rviz2',
        arguments=['-d', PathJoinSubstitution(
            [FindPackageShare('x3_uav_bringup'), 'rviz', 'drone.rviz'])],
        parameters=[{'use_sim_time': True}],
        condition=IfCondition(LaunchConfiguration('use_rviz')))

    return LaunchDescription(arguments + environment + [gz_sim, clock_bridge] + robots + [rviz])
