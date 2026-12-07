# SewerX ROS 2 Bridge — Laptop + ESP32, No Raspberry Pi Needed

**Idea:** Your laptop is the brain. It runs ROS 2. Your ESP32 is only the hands — it drives the motors.

```
Laptop (Ubuntu + ROS 2)  --USB / Wi-Fi serial-->  ESP32  --> L298N --> 4WD motors
  /cmd_vel (Twist)            "M 150 150"            PWM + direction
  obstacle-stop node          safety stop if no command for 1 sec
```

You already have everything: laptop, ESP32, L298N, 4WD chassis, ESP32-CAM (optional, keep it separate for video).

## What you need to do — in order

### 1. Wire it (10 mins)
| L298N | ESP32 | Notes |
|---|---|---|
| ENA | GPIO 25 | Left speed (PWM) |
| IN1 | GPIO 26 | Left direction |
| IN2 | GPIO 27 | Left direction |
| IN3 | GPIO 32 | Right direction |
| IN4 | GPIO 14 | Right direction |
| ENB | GPIO 33 | Right speed (PWM) |
| GND | GND | **Must be common ground** |
| 12V / VIN | Battery + (6-12V pack) | Motors power |
| 5V out | — | Do NOT power ESP32 from this if battery >12V. Power ESP32 from laptop USB. |

Left motors together to OUT1/OUT2, right motors together to OUT3/OUT4.

### 2. Flash the ESP32
1. Open Arduino IDE, install ESP32 board if you haven't.
2. Open `esp32/sewerx_esp32.ino`
3. Select your ESP32 board + port, Upload.
4. Open Serial Monitor at 115200, type `M 150 150` + Enter — both sides should go forward. Type `M 0 0` to stop. Type `M -150 150` to turn.
5. If nothing moves, check wiring + battery first, not code.

### 3. Run the laptop bridge
On your Ubuntu laptop with ROS 2 installed:
```bash
pip3 install pyserial
# find your ESP32 port
ls /dev/ttyUSB*
# usually /dev/ttyUSB0. If it's /dev/ttyACM0, change the port below.

cd ~/sewerx_ros2_bridge/laptop
python3 sewerx_bridge.py --ros-args -p port:=/dev/ttyUSB0
```

In a 2nd terminal, test it — publish continuously, Ctrl+C to stop
(do NOT add `--once`: the watchdog stops the rover if no `/cmd_vel`
arrives for 0.5 s, so `--once` only gives a short jolt):
```bash
# drive forward (Ctrl+C to stop — the watchdog then stops the rover)
ros2 topic pub /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.2}, angular: {z: 0.0}}"
# turn (Ctrl+C to stop)
ros2 topic pub /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.0}, angular: {z: 0.5}}"
# stop explicitly: publish 0, 0 continuously, then Ctrl+C
ros2 topic pub /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.0}, angular: {z: 0.0}}"
```

Or use keyboard teleop:
```bash
sudo apt install ros-humble-teleop-twist-keyboard
ros2 run teleop_twist_keyboard teleop_twist_keyboard
```

### 4. Add your obstacle-stop (you already built this)
Your existing node publishes distance and outputs STOP / FORWARD. Wire it in like this:
- If distance < 0.25 m, publish `linear.x = 0, angular.z = 0` on `/cmd_vel`
- Else, pass through the normal `/cmd_vel`

The bridge already has a safety watchdog: if no `/cmd_vel` for 0.5 sec, it sends `M 0 0` to the ESP32.

### 5. Record your Terradepth proof (30 mins)
1. Phone video, 60 sec, landscape:
   - Show laptop terminal publishing `/cmd_vel`
   - Show rover moving forward, turning, then stopping on obstacle
   - Show Gazebo TurtleBot3 + Nav2 on the same laptop screen for 10 sec
2. Push code to GitHub, add the video link to your README and resume.
3. That link is what you send Terradepth — it proves ROS 2 on real hardware without a Pi.

## Troubleshooting
- `Permission denied on /dev/ttyUSB0`: `sudo usermod -a -G dialout $USER`, then log out / log in.
- `ModuleNotFoundError: serial`: `pip3 install pyserial`
- Rover moves but one side backwards: swap IN1/IN2 or IN3/IN4 for that side in the .ino file.
- Rover spins instead of going straight: left/right PWM is not balanced — lower `max_pwm` in the Python file to 180 and test again.
- No serial output: baud must be 115200 on both sides.

## Files
- `laptop/sewerx_bridge.py` — ROS 2 node, subscribes to `/cmd_vel`, sends `M <left> <right>` over serial
- `esp32/sewerx_esp32.ino` — ESP32, parses `M`, drives L298N, auto-stops after 1 sec silence
