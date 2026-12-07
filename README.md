# Jetson Orin Nano control of ROSMASTER A1

The program that runs on the Yahboom ROSMASTER A1's Jetson Orin Nano so the web dashboard
(ClivenHew/AWS-Dashboard, hosted on AWS) can control it with **high-level commands**.

The dashboard no longer talks to the robot's ROS topics. It sends numbered commands
("case 120: move 1 m at 0.3 m/s"), and this program checks them, carries them out on the robot
and sends back status, LiDAR and camera images. The safety stop runs here, on the robot, so it
works even when the 4G link drops.

```
 Dashboard on AWS                     Tailscale (port 9090)          ROSMASTER A1 Jetson
 ----------------                     ---------------------          -------------------
 sends  /dashboard/command  ------------------------------------>   rosbridge -> main.py (match/case)
                                                                          |  driveRobot.py, moveDistance.py, ...
 reads  /dashboard/status   <------------------------------------         v
        /dashboard/result                                           /cmd_vel /Buzzer /Servo -> Ackman_driver_A1
        /dashboard/scan            (LiDAR, 5 Hz, 360 points)        /voltage /vel_raw /imu ... <- Ackman_driver_A1
        /dashboard/camera/...      (JPEG, only when someone watches)  /scan <- LiDAR, images <- Nuwa camera
```

## Folders

| Folder | What it is |
|---|---|
| `src/` | The ROS 2 workspace source folder (what `colcon build` builds) |
| `src/rosmaster_control/` | The ROS 2 package: `main.py` and one script per action |
| `scripts/` | Start script and systemd service that run everything at boot |

Each folder has its own README.

## Commands (cases)

| Case | Action | Values sent with it |
|---|---|---|
| 0 | Check the robot is ready (chassis driver, sensors) | - |
| 10 | Wait for the next command | - |
| 100 | Drive (manual driving). Must be repeated within 0.5 s or the robot stops | `linear` m/s, `angular` rad/s |
| 110 | Stop | - |
| 120 | Move straight a set distance (uses the robot's wheel speed) | `distance` m (negative = reverse), `speed` m/s |
| 200 / 210 | Buzzer on / off | - |
| 300 | Set servos | `s1` 0-180, `s2` 0-100 |
| 400 | Camera view to stream | `view`: `colour`, `depth` or `off` |
| 900 | Print readings to the robot log | - |
| 999 | Restart: stop, clear queued commands, re-check the robot | - |
| 1000 | Exit program (local terminal menu only) | - |

Safety, all enforced on the robot:
* Speed limits from `config/rosmaster_control.yaml` (0.5 m/s, 1.0 rad/s), whatever the dashboard sends.
* Manual driving stops 0.5 s after the last drive command.
* No heartbeat from the dashboard for 1.5 s (4G drop, server down) = stop and refuse motion.
* Stop (110) interrupts a running move immediately.

---

## Set it up on the Jetson (step by step)

Do this on the Jetson (keyboard and screen, or RustDesk). Open a terminal with Ctrl+Alt+T.
Lines starting with `$` are commands: type them without the `$`.
Before you start, push this repository to GitHub from your PC.

### Step 1: Switch off the old rosbridge service

The new program starts its own rosbridge, so the one set up earlier must stop:

```
$ sudo systemctl disable --now rosbridge
```

### Step 2: Check OpenCV is installed (needed for the camera images)

```
$ python3 -c "import cv2, numpy; print(cv2.__version__)"
```

If it prints a version number, go on. If it says `No module named 'cv2'`:

```
$ sudo apt install -y python3-opencv
```

### Step 3: Download this repository

```
$ cd ~
$ git clone https://github.com/ClivenHew/Jetson-Orin-Nano-Control-of-ROSMaster-A1.git
```

If the repository is private, GitHub asks for a user name and password: use your GitHub user
name and a personal access token (GitHub > Settings > Developer settings > Personal access tokens)
as the password.

### Step 4: Build it

```
$ source /opt/ros/humble/setup.bash
$ source /home/jetson/yahboomcar_ros2_ws/yahboomcar_ws/install/setup.bash
$ cd ~/Jetson-Orin-Nano-Control-of-ROSMaster-A1
$ colcon build --symlink-install
```

It should end with `Summary: 1 package finished`. Use your own Yahboom workspace path on the
second line if it is different (`grep source ~/start_ackman.sh` shows it).

### Step 5: Find the LiDAR and camera launch files

The chassis driver does not start the LiDAR or the depth camera. Find their packages:

```
$ ros2 pkg list | grep -i -E "lidar|ascamera|camera|orbbec"
```

For each package it lists, see its launch files (replace `<package>`):

```
$ ls $(ros2 pkg prefix <package>)/share/<package>/launch
```

Try one by hand, then check the topics in a second terminal:

```
$ ros2 launch <package> <file.launch.py>
$ ros2 topic list | grep -i -E "scan|image|rgb|depth"     # in a second terminal
```

The LiDAR is right when `/scan` appears. The camera is right when image topics appear.
Write down: the LiDAR package and launch file, the camera package and launch file, and the
names of the colour image topic and the depth image topic. Press Ctrl+C to stop them.

Send these to Claude if unsure; it can check them.

### Step 6: Put those names in the settings

```
$ nano ~/Jetson-Orin-Nano-Control-of-ROSMaster-A1/scripts/start_rosmaster_control.sh
```

Fill in `LIDAR_PACKAGE`, `LIDAR_LAUNCH`, `CAMERA_PACKAGE`, `CAMERA_LAUNCH`. Check the
`YAHBOOM_WS` line too. Save with Ctrl+O, Enter, exit with Ctrl+X.

```
$ nano ~/Jetson-Orin-Nano-Control-of-ROSMaster-A1/src/rosmaster_control/config/rosmaster_control.yaml
```

Set `colour_topic` and `depth_topic` to the image topics from step 5. Save and exit.

### Step 7: Test with the local menu (no dashboard needed)

Lift the wheels off the ground or keep the robot's remote within reach.

```
$ export ROS_DOMAIN_ID=62
$ source ~/Jetson-Orin-Nano-Control-of-ROSMaster-A1/install/setup.bash
$ ros2 run rosmaster_control main --menu --ros-args --params-file ~/Jetson-Orin-Nano-Control-of-ROSMaster-A1/src/rosmaster_control/config/rosmaster_control.yaml
```

It prints `Robot ready.` and the menu. Try `200` (buzzer on), `210` (off), `300` (servos),
`900` (readings), then `120` with 0.3 m at 0.2 m/s. Choose `1000` to exit.

### Step 8: Test the full start script

```
$ bash ~/Jetson-Orin-Nano-Control-of-ROSMaster-A1/scripts/start_rosmaster_control.sh
```

Look for `Rosbridge WebSocket server started on port 9090` and `Robot ready.` Press Ctrl+C.

### Step 9: Start it at every boot

```
$ sudo cp ~/Jetson-Orin-Nano-Control-of-ROSMaster-A1/scripts/rosmaster-control.service /etc/systemd/system/
$ sudo systemctl daemon-reload
$ sudo systemctl enable --now rosmaster-control
$ systemctl status rosmaster-control          # active (running). Press q to leave.
```

### Step 10: Reboot test

```
$ sudo reboot
```

After a minute: `systemctl status rosmaster-control` shows running, and the dashboard's
ROSMASTER page shows Online once the dashboard update is pushed.

---

## Updating later

```
$ cd ~/Jetson-Orin-Nano-Control-of-ROSMaster-A1
$ git pull
$ source /opt/ros/humble/setup.bash && source /home/jetson/yahboomcar_ros2_ws/yahboomcar_ws/install/setup.bash
$ colcon build --symlink-install
$ sudo systemctl restart rosmaster-control
```

## Logs

* Live program output: `journalctl -u rosmaster-control -f`
* Program log files: `~/ROSMaster Logs/ControlLog_<date>_<time>.txt`

## Troubleshooting

| What you see | Why | Fix |
|---|---|---|
| `Package 'rosmaster_control' not found` | Workspace not built or not sourced | Redo step 4; check `CONTROL_WS` in the start script |
| `Chassis driver not detected` | Ackman driver not running, or ROS_DOMAIN_ID differs | `systemctl status ackman`; both must use 62 |
| `Servo ... yahboomcar_msgs not found` | Yahboom workspace not sourced | Check `YAHBOOM_WS` in the start script |
| `Link to webserver lost. Robot stopped` | No heartbeat from the dashboard for 1.5 s | Normal when the dashboard is off; check Tailscale on both ends |
| Dashboard shows no camera image | Wrong topic names, or camera not started | Redo steps 5 and 6; `ros2 topic hz <topic>` |
| `Cannot assign requested address` | Tailscale not up yet at boot | Nothing: the service restarts every 5 s |
