# x3_uav_gz

[X3 UAV](../README.md) / x3_uav_gz

The Gazebo Sim world, and a launch file that adds a drone with its topic bridge to a running Gazebo:

```bash
ros2 launch x3_uav_gz spawn_x3_uav.launch.py robot_name:=r3 spawn_y:=3.0
```

It also starts `scripts/position_hold.py`, which keeps the drone in place when no commands arrive. Its settings are in
[how it works](../README.md#how-it-works).
