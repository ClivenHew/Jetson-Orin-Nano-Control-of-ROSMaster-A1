# launch: start files

What this folder is: ROS 2 launch files.

| File | What it starts |
|---|---|
| `rosmaster_control.launch.py` | rosbridge on the Tailscale address (port 9090), the `main` program with the settings from `config/`, and the LiDAR / camera launch files when their names are given |

Arguments: `address`, `port`, `lidar_package`, `lidar_launch`, `camera_package`, `camera_launch`.
`scripts/start_rosmaster_control.sh` fills them in.
