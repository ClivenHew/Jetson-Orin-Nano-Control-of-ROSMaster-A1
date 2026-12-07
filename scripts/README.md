# scripts: start at boot

What this folder is: the files that start the control program automatically when the Jetson boots.

| File | Goes to | What it does |
|---|---|---|
| `start_rosmaster_control.sh` | stays here | Loads ROS 2 and the Yahboom workspace (which contains this package), sets the robot variables, then launches rosbridge + the program (+ LiDAR and camera if set) |
| `rosmaster-control.service` | `/etc/systemd/system/` | Runs the start script at boot as user `jetson`, restarts it if it stops |

Settings to check at the top of `start_rosmaster_control.sh`: `YAHBOOM_WS`,
`TAILSCALE_IP`, and the LiDAR and camera launch names.

Commands:

```
sudo systemctl status rosmaster-control      # is it running
journalctl -u rosmaster-control -f           # live output
sudo systemctl restart rosmaster-control     # after a change
sudo systemctl disable --now rosmaster-control   # stop it starting at boot
```

This replaces the earlier `rosbridge.service`; disable that one (step 1 of the main README).
