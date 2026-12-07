# config: settings

What this folder is: the settings file loaded by the launch file.

| File | What it holds |
|---|---|
| `rosmaster_control.yaml` | Speed limits, timeouts, LiDAR and camera topic names, stream rates and image size |

After changing it: `sudo systemctl restart rosmaster-control` (no rebuild needed with
`colcon build --symlink-install`).
