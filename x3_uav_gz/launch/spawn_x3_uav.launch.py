"""Spawn one X3 drone, with its bridge, into a running Gazebo Sim.

robot_name is the ROS namespace, the Gazebo model name and the prefix of all frames and joints.
Empty: one robot without namespace.
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import Command, LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare


DEFAULT_MODEL = 'x3_uav'  # Gazebo model name when robot_name is empty

# Gazebo topic, ROS topic, ROS type, Gazebo type
TO_ROS = [
    ('odom', 'odom',
     'nav_msgs/msg/Odometry', 'gz.msgs.Odometry'),
    ('odometry_with_covariance', 'odometry_with_covariance',
     'nav_msgs/msg/Odometry', 'gz.msgs.OdometryWithCovariance'),
    ('joint_states', 'joint_states',
     'sensor_msgs/msg/JointState', 'gz.msgs.Model'),
    ('tf', '/tf',
     'tf2_msgs/msg/TFMessage', 'gz.msgs.Pose_V'),
    ('imu/data', 'imu/data',
     'sensor_msgs/msg/Imu', 'gz.msgs.IMU'),
    ('front_camera/image', 'front_camera/color/image_raw',
     'sensor_msgs/msg/Image', 'gz.msgs.Image'),
    ('front_camera/depth_image', 'front_camera/depth_image/image_raw',
     'sensor_msgs/msg/Image', 'gz.msgs.Image'),
    ('front_camera/camera_info', 'front_camera/camera_info',
     'sensor_msgs/msg/CameraInfo', 'gz.msgs.CameraInfo'),
    ('bottom_camera/image', 'bottom_camera/color/image_raw',
     'sensor_msgs/msg/Image', 'gz.msgs.Image'),
    ('bottom_camera/depth_image', 'bottom_camera/depth_image/image_raw',
     'sensor_msgs/msg/Image', 'gz.msgs.Image'),
    ('bottom_camera/camera_info', 'bottom_camera/camera_info',
     'sensor_msgs/msg/CameraInfo', 'gz.msgs.CameraInfo'),
]
TO_GAZEBO = [
    # /cmd_vel goes through position_hold.py first
    ('cmd_vel', 'flight_controller/cmd_vel',
     'geometry_msgs/msg/Twist', 'gz.msgs.Twist'),
    ('enable', 'enable',
     'std_msgs/msg/Bool', 'gz.msgs.Boolean'),
]
# published even when nobody listens yet; everything else is only transferred while subscribed to
ALWAYS = ('tf', 'joint_states')

# Gazebo gives point clouds with x forward, not in the optical frame of the images,
# so each cloud has its own bridge that sets the right frame: Gazebo topic, ROS topic, frame
CLOUDS = [
    ('front_camera/points', 'front_camera/points', 'front_camera_link'),
    ('bottom_camera/points', 'bottom_camera/points', 'bottom_camera_link'),
]


def bridge_parameters(model):
    """Bridge settings: Gazebo topics are /<model>/..., ROS topics are in the namespace."""
    parameters = {'use_sim_time': True, 'bridge_names': []}
    for direction, topics in (('GZ_TO_ROS', TO_ROS), ('ROS_TO_GZ', TO_GAZEBO)):
        for gz_topic, ros_topic, ros_type, gz_type in topics:
            name = gz_topic.replace('/', '_')
            parameters['bridge_names'].append(name)
            parameters[f'bridges.{name}.gz_topic_name'] = f'/{model}/{gz_topic}'
            parameters[f'bridges.{name}.ros_topic_name'] = ros_topic
            parameters[f'bridges.{name}.ros_type_name'] = ros_type
            parameters[f'bridges.{name}.gz_type_name'] = gz_type
            parameters[f'bridges.{name}.direction'] = direction
            parameters[f'bridges.{name}.lazy'] = (
                direction == 'GZ_TO_ROS' and gz_topic not in ALWAYS)
    return parameters


def launch_setup(context):
    robot_name = LaunchConfiguration('robot_name').perform(context)
    model = robot_name or DEFAULT_MODEL
    frame_prefix = f'{robot_name}/' if robot_name else ''

    robot_description = ParameterValue(Command([
        'xacro ', PathJoinSubstitution(
            [FindPackageShare('x3_uav_description'), 'urdf', 'x3_uav.urdf.xacro']),
        f' robot_name:={robot_name}',
        ' use_gz:=true',
        ' use_camera:=', LaunchConfiguration('use_camera'),
    ]), value_type=str)

    nodes = [
        Node(
            package='robot_state_publisher', executable='robot_state_publisher',
            namespace=robot_name, output='screen',
            parameters=[{'robot_description': robot_description, 'use_sim_time': True}]),
        Node(
            package='ros_gz_sim', executable='create', namespace=robot_name, output='screen',
            arguments=[
                '-name', model,
                '-topic', 'robot_description',
                '-x', LaunchConfiguration('spawn_x'),
                '-y', LaunchConfiguration('spawn_y'),
                '-z', LaunchConfiguration('spawn_z'),
                '-R', LaunchConfiguration('spawn_roll'),
                '-P', LaunchConfiguration('spawn_pitch'),
                '-Y', LaunchConfiguration('spawn_yaw')]),
        Node(
            package='ros_gz_bridge', executable='parameter_bridge', namespace=robot_name,
            output='screen', parameters=[bridge_parameters(model)]),
        # stops the drone when commands stop, and holds its position
        Node(
            package='x3_uav_gz', executable='position_hold.py', namespace=robot_name,
            output='screen', parameters=[{'use_sim_time': True}]),
    ]
    for gz_topic, ros_topic, frame in CLOUDS:
        nodes.append(Node(
            package='ros_gz_bridge', executable='parameter_bridge', namespace=robot_name,
            name=gz_topic.replace('/', '_') + '_bridge', output='screen',
            parameters=[{
                'use_sim_time': True,
                'override_frame_id': frame_prefix + frame,
                'bridge_names': ['cloud'],
                'bridges.cloud.gz_topic_name': f'/{model}/{gz_topic}',
                'bridges.cloud.ros_topic_name': ros_topic,
                'bridges.cloud.gz_type_name': 'gz.msgs.PointCloudPacked',
                'bridges.cloud.ros_type_name': 'sensor_msgs/msg/PointCloud2',
                'bridges.cloud.direction': 'GZ_TO_ROS',
                'bridges.cloud.lazy': True}]))
    if robot_name:
        # common frame for several robots. Gazebo gives the odometry in world coordinates
        nodes.append(Node(
            package='tf2_ros', executable='static_transform_publisher', namespace=robot_name,
            arguments=['--frame-id', 'world', '--child-frame-id', f'{frame_prefix}odom']))
    return nodes


def generate_launch_description():
    true_false = ['true', 'false']
    return LaunchDescription([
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
        OpaqueFunction(function=launch_setup),
    ])
