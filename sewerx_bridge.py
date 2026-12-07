#!/usr/bin/env python3
"""
SewerX ROS 2 Bridge — Laptop side
Subscribes to /cmd_vel (geometry_msgs/Twist) and sends motor commands
to the ESP32 over USB serial as:  M <left_pwm> <right_pwm>

Example:  M 150 150  = forward,  M -150 150 = turn left,  M 0 0 = stop

Run:
  pip3 install pyserial
  python3 sewerx_bridge.py --ros-args -p port:=/dev/ttyUSB0 -p baud:=115200

Test in another terminal (publish continuously — do NOT add --once:
the watchdog stops the rover if no /cmd_vel arrives for 0.5 s, so
--once only gives a short jolt; Ctrl+C to stop):
  ros2 topic pub /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.2}, angular: {z: 0.0}}"
"""
import math
import time

import rclpy
import serial
from rclpy.node import Node
from geometry_msgs.msg import Twist


class SewerXBridge(Node):
    def __init__(self):
        super().__init__('sewerx_bridge')

        self.declare_parameter('port', '/dev/ttyUSB0')
        self.declare_parameter('baud', 115200)
        self.declare_parameter('wheel_base', 0.22)  # metres, distance between left/right wheels
        self.declare_parameter('max_linear_speed', 0.5)  # m/s that maps to max_pwm
        self.declare_parameter('max_pwm', 200)

        port = self.get_parameter('port').get_parameter_value().string_value
        baud = self.get_parameter('baud').get_parameter_value().integer_value
        self.wheel_base = self.get_parameter('wheel_base').get_parameter_value().double_value
        self.max_linear_speed = self.get_parameter('max_linear_speed').get_parameter_value().double_value
        self.max_pwm = self.get_parameter('max_pwm').get_parameter_value().integer_value

        try:
            self.ser = serial.Serial(port, baud, timeout=1)
            time.sleep(2)  # let ESP32 reset after serial opens
            self.get_logger().info(f'Connected to ESP32 on {port} at {baud}')
        except Exception as e:
            self.get_logger().error(f'Could not open {port}: {e}')
            self.get_logger().error('Check: ls /dev/ttyUSB*  and  sudo usermod -a -G dialout $USER')
            raise

        self.last_cmd_time = time.time()
        self.subscription = self.create_subscription(Twist, 'cmd_vel', self.cmd_callback, 10)
        # Safety watchdog: stop if no cmd_vel for 0.5s
        self.create_timer(0.1, self.watchdog)
        self.get_logger().info('SewerX bridge ready. Listening on /cmd_vel')

    def cmd_callback(self, msg: Twist):
        self.last_cmd_time = time.time()
        linear = float(msg.linear.x)
        angular = float(msg.angular.z)

        # Differential drive: left/right wheel linear speeds
        left_speed = linear - angular * self.wheel_base / 2.0
        right_speed = linear + angular * self.wheel_base / 2.0

        left_pwm = int(max(-self.max_pwm, min(self.max_pwm,
                        left_speed / self.max_linear_speed * self.max_pwm)))
        right_pwm = int(max(-self.max_pwm, min(self.max_pwm,
                        right_speed / self.max_linear_speed * self.max_pwm)))

        self.send_motors(left_pwm, right_pwm)

    def send_motors(self, left: int, right: int):
        try:
            line = f'M {left} {right}\n'
            self.ser.write(line.encode())
        except Exception as e:
            self.get_logger().warn(f'Serial write failed: {e}')

    def watchdog(self):
        if time.time() - self.last_cmd_time > 0.5:
            self.send_motors(0, 0)
            self.last_cmd_time = time.time()  # avoid spamming, but keep stopping


def main(args=None):
    rclpy.init(args=args)
    node = SewerXBridge()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.send_motors(0, 0)
    finally:
        try:
            node.ser.close()
        except Exception:
            pass
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
