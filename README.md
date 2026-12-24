<img src="images/banner.svg" alt="X3 quadcopter with two depth cameras" width="100%">

<p align="center">
<a href="#build">Build</a> &nbsp;|&nbsp;
<a href="#run">Run</a> &nbsp;|&nbsp;
<a href="#fly">Fly</a> &nbsp;|&nbsp;
<a href="#how-it-works">How it works</a> &nbsp;|&nbsp;
<a href="#launch-arguments">Arguments</a>
</p>

The X3 quadcopter with two depth cameras and an IMU, for ROS 2 Jazzy and Gazebo Sim (Harmonic). Let go of the controls and
it stays where it is.

<img src="images/views.svg" alt="The X3 from the front, the side and the top" width="100%">

## Packages

| Package | What is inside |
|---|---|
| [`x3_uav_description`](x3_uav_description) | URDF/xacro, meshes, display launch |
| [`x3_uav_gz`](x3_uav_gz) | Gazebo Sim world, spawn launch, position hold |
| [`x3_uav_bringup`](x3_uav_bringup) | Main launch files: one or two drones |

## Build

```bash
cd ~/ros2_ws
rosdep install --from-paths src --ignore-src -r -y
colcon build --packages-up-to x3_uav_bringup
source install/setup.bash
```

## Run

```bash
ros2 launch x3_uav_bringup robot.launch.py                                 # one drone
ros2 launch x3_uav_bringup multi_robot.launch.py                           # two drones: r1, r2
ros2 launch x3_uav_bringup robot.launch.py gz_gui:=false use_rviz:=false   # no windows
ros2 launch x3_uav_description display.launch.py                           # model only
```

## Fly

```bash
ros2 topic pub -r 10 /cmd_vel geometry_msgs/msg/Twist "{linear: {z: 0.5}}"    # up
ros2 run teleop_twist_keyboard teleop_twist_keyboard                          # t: up, b: down
ros2 topic pub --once /enable std_msgs/msg/Bool "{data: false}"               # motors off
```

Commands are plain `geometry_msgs/Twist` in the frame of the drone. It takes off as soon as `linear.z` is positive.

<img src="images/hold.svg" alt="The drone flies while commands arrive, brakes after 0.5 s without one, then holds its position" width="100%">

| Topic | Contents |
|---|---|
| `/cmd_vel`, `/enable` (in) | Speed, motors on or off |
| `/odom`, `/odometry_with_covariance`, `/tf` | True pose from Gazebo |
| `/imu/data`, `/joint_states` | IMU, rotors |
| `/front_camera/...`, `/bottom_camera/...` | `color/image_raw`, `depth_image/image_raw`, `points`, `camera_info` |

With two drones, all topics are in `/r1` and `/r2`, and frames start with `r1/` and `r2/`. Both share the frame `world`.

For compressed images:

```bash
ros2 run image_transport republish raw compressed --ros-args \
  -r in:=/front_camera/color/image_raw -r out/compressed:=/front_camera/color/compressed
```

## Launch arguments

<details>
<summary>All arguments of <code>robot.launch.py</code></summary>

| Argument | Default | Meaning |
|---|---|---|
| `use_rviz` | `true` | RViz |
| `robot_name` | empty | Namespace and frame prefix |
| `use_camera` | `true` | Simulate the two depth cameras |
| `gz_gui` | `true` | Gazebo window (`false`: server only) |
| `gz_headless_rendering` | `false` | Render sensors with no display (SSH, servers) |
| `gz_paused` | `false` | Start paused |
| `gz_verbose` | `1` | Gazebo log level, 0-4 |
| `world` | `empty_world.world` | File in `x3_uav_gz/worlds`, or a full path |

Print them in the terminal with `ros2 launch x3_uav_bringup robot.launch.py -s`.

</details>

## How it works

<img src="images/flow.svg" alt="From cmd_vel through position hold to the four rotors" width="100%">

The flight controller is a Gazebo plugin (`MulticopterVelocityControl`), so there is no ros2_control, no mock hardware and
no real-robot launch. The plugin only controls speed and repeats the last command forever. `position_hold.py` in
`x3_uav_gz` adds the timeout and holds position, height and heading.

| `position_hold` parameter | Default | Meaning |
|---|---|---|
| `command_timeout` | 0.5 s | Older commands count as 0 |
| `position_gain`, `yaw_gain` | 1.0, 1.5 | How hard it corrects position and heading |
| `max_hold_speed` | 0.4 | Limit of the correction (m/s, rad/s) |

Gazebo gives point clouds with x forward, not in the optical frame of the images. So the point cloud has its own bridge
node, which sets the right frame.

## Old files

[`legacy`](legacy) keeps older URDF versions. colcon skips it. `x3_uav_description/meshes` also has meshes of other drones
(about 90 MB) that this robot does not use.

## License

Not chosen yet: `package.xml` still says `TODO: License declaration`.
