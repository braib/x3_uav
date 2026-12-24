#!/usr/bin/env python3
"""Keep the drone still when nobody commands it.

    cmd_vel (geometry_msgs/Twist)  ->  flight_controller/cmd_vel (geometry_msgs/Twist)

The Gazebo flight controller follows the last speed it received forever, and at speed 0 it slides
slowly because it controls speed, not position. This node adds what is missing:

- commands older than `command_timeout` count as 0
- each direction without a command (horizontal, height, heading) brakes and is then held in place
- before the first command nothing is sent: the drone stays on the ground with its motors off
"""

import math

import rclpy
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node

RATE = 50.0  # Hz


def clamp(value, limit):
    return max(-limit, min(limit, value))


def wrap(angle):
    return math.atan2(math.sin(angle), math.cos(angle))


class Hold:
    """Target of one direction: set once the drone has slowed down, dropped by a command."""

    def __init__(self, stopped_speed):
        self.stopped_speed = stopped_speed
        self.target = None

    def update(self, commanded, speed, value):
        if commanded:
            self.target = None
        elif self.target is None and speed < self.stopped_speed:
            self.target = value
        return self.target


class PositionHold(Node):

    def __init__(self):
        super().__init__('position_hold')
        self.timeout = self.declare_parameter('command_timeout', 0.5).value  # s
        self.gain = self.declare_parameter('position_gain', 1.0).value       # 1/s
        self.yaw_gain = self.declare_parameter('yaw_gain', 1.5).value        # 1/s
        self.max_speed = self.declare_parameter('max_hold_speed', 0.4).value  # m/s, rad/s

        self.command = Twist()
        self.command_time = None  # None until the first command: motors off
        self.odom = None
        self.horizontal, self.height, self.heading = Hold(0.08), Hold(0.08), Hold(0.08)

        self.publisher = self.create_publisher(Twist, 'flight_controller/cmd_vel', 10)
        self.create_subscription(Twist, 'cmd_vel', self.on_command, 10)
        self.create_subscription(Odometry, 'odom', self.on_odom, 10)
        self.create_timer(1.0 / RATE, self.update)

    def on_command(self, command):
        if self.command_time is None and command == Twist():
            return  # a zero command does not start the motors
        self.command = command
        self.command_time = self.get_clock().now()

    def on_odom(self, odom):
        self.odom = odom

    def update(self):
        if self.command_time is None or self.odom is None:
            return
        age = (self.get_clock().now() - self.command_time).nanoseconds * 1e-9
        command = self.command if age < self.timeout else Twist()

        position = self.odom.pose.pose.position
        q = self.odom.pose.pose.orientation
        yaw = math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y ** 2 + q.z ** 2))
        speed = self.odom.twist.twist

        output = Twist()
        output.linear.x, output.linear.y = command.linear.x, command.linear.y
        output.linear.z, output.angular.z = command.linear.z, command.angular.z

        target = self.horizontal.update(
            command.linear.x != 0 or command.linear.y != 0,
            math.hypot(speed.linear.x, speed.linear.y), (position.x, position.y))
        if target is not None:
            # error in the world, speed command in the frame of the drone
            dx, dy = target[0] - position.x, target[1] - position.y
            output.linear.x = clamp(
                self.gain * (math.cos(yaw) * dx + math.sin(yaw) * dy), self.max_speed)
            output.linear.y = clamp(
                self.gain * (-math.sin(yaw) * dx + math.cos(yaw) * dy), self.max_speed)

        target = self.height.update(command.linear.z != 0, abs(speed.linear.z), position.z)
        if target is not None:
            output.linear.z = clamp(self.gain * (target - position.z), self.max_speed)

        target = self.heading.update(command.angular.z != 0, abs(speed.angular.z), yaw)
        if target is not None:
            output.angular.z = clamp(self.yaw_gain * wrap(target - yaw), self.max_speed)

        self.publisher.publish(output)


def main():
    rclpy.init()
    try:
        rclpy.spin(PositionHold())
    except (KeyboardInterrupt, ExternalShutdownException):
        pass


if __name__ == '__main__':
    main()
