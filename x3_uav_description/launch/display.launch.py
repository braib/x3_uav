"""Show the X3 drone model in RViz, with sliders for the joints.

    ros2 launch x3_uav_description display.launch.py
    ros2 launch x3_uav_description display.launch.py gui:=false     # no slider window
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition, UnlessCondition
from launch.substitutions import Command, LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    true_false = ['true', 'false']
    gui = LaunchConfiguration('gui')
    use_rviz = LaunchConfiguration('use_rviz')
    use_sim_time = LaunchConfiguration('use_sim_time')
    use_gz = LaunchConfiguration('use_gz')

    arguments = [
        DeclareLaunchArgument('gui', default_value='true', choices=true_false,
                              description='joint slider window'),
        DeclareLaunchArgument('use_rviz', default_value='true', choices=true_false,
                              description='RViz'),
        DeclareLaunchArgument('use_sim_time', default_value='false', choices=true_false,
                              description='use the /clock topic'),
        # these only change the URDF text, no controller or simulator is started
        DeclareLaunchArgument('use_gz', default_value='false', choices=true_false,
                              description='Gazebo tags in the URDF'),
    ]

    description_pkg = FindPackageShare('x3_uav_description')
    robot_description = ParameterValue(Command([
        'xacro ', PathJoinSubstitution([description_pkg, 'urdf', 'x3_uav.urdf.xacro']),
        ' use_gz:=', use_gz,
    ]), value_type=str)

    robot_state_publisher = Node(
        package='robot_state_publisher', executable='robot_state_publisher', output='screen',
        parameters=[{'robot_description': robot_description,
                     'use_sim_time': use_sim_time}])

    joint_state_publisher = Node(
        package='joint_state_publisher', executable='joint_state_publisher',
        parameters=[{'use_sim_time': use_sim_time}],
        condition=UnlessCondition(gui))

    joint_state_publisher_gui = Node(
        package='joint_state_publisher_gui', executable='joint_state_publisher_gui',
        parameters=[{'use_sim_time': use_sim_time}],
        condition=IfCondition(gui))

    rviz = Node(
        package='rviz2', executable='rviz2', name='rviz2',
        arguments=['-d', PathJoinSubstitution([description_pkg, 'rviz', 'display.rviz'])],
        parameters=[{'use_sim_time': use_sim_time}],
        condition=IfCondition(use_rviz))

    return LaunchDescription(arguments + [
        robot_state_publisher,
        joint_state_publisher,
        joint_state_publisher_gui,
        rviz,
    ])
