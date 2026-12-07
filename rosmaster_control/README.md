# rosmaster_control/rosmaster_control: the Python code

What this folder is: the program itself. `main.py` is the overall structure: it receives a
numbered command from the dashboard and runs one `case`, like the S9 HP Linux `main.py`.
Every action and every data stream is in its own script.

## Overall structure

| File | Role |
|---|---|
| `main.py` | The match/case loop: case 0 check robot, case 10 wait for a command, then one case per action |
| `rosInterface.py` | All ROS 2 connections: reads the Yahboom topics, receives `/dashboard/command`, holds the publishers |
| `safetyWatchdog.py` | Background thread: stops the robot if driving commands or the dashboard heartbeat stop arriving |
| `terminalMenu.py` | Optional typed menu (`--menu`) to test every case without the dashboard |
| `logData.py` | Writes timestamped lines to `~/ROSMaster Logs/ControlLog_*.txt` |
| `publishResult.py` | Sends the outcome of each command to the dashboard (`/dashboard/result`) |

## Actions (one per case)

| File | Case | Action |
|---|---|---|
| `checkRobotReady.py` | 0 | Waits for the chassis driver (`/voltage`) and reports which sensors are streaming |
| `driveRobot.py` | 100 | Manual driving within the speed limits |
| `stopRobot.py` | 110 | Stops all motion |
| `moveDistance.py` | 120 | Drives straight a set distance using the measured wheel speed |
| `setBuzzer.py` | 200 / 210 | Buzzer on / off |
| `setServos.py` | 300 | Sets servo S1 (0-180) and S2 (0-100) |
| `setCameraView.py` | 400 | Chooses which camera image to stream: colour, depth or off |
| `printStatus.py` | 900 | Prints and logs the current readings |

## Data sent to the dashboard

| File | Topic | What |
|---|---|---|
| `publishStatus.py` | `/dashboard/status` | Voltage, speed, IMU, magnetometer, joints, mode, link, sensor rates (5 Hz, JSON) |
| `streamLidar.py` | `/dashboard/scan` | LiDAR ranges, 360 points rounded to cm (5 Hz, JSON) |
| `streamCamera.py` | `/dashboard/camera/colour/compressed`, `/dashboard/camera/depth/compressed` | 320 px JPEG frames, 5 Hz, only while the dashboard asks (case 400). Depth is coloured: red near, blue far |

## Adding a new action

1. Write `myAction.py` with one function that returns `(True/False, "message")`.
2. Import it in `main.py` and add a `case "NNN":` that calls it, reports the result and goes back to `state = "10"`.
3. Add it to the menu in `terminalMenu.py` and to the tables in this README.
4. On the dashboard side, send `{"case": "NNN", ...}`.
