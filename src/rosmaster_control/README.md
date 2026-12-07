# rosmaster_control: the ROS 2 package

What this folder is: the ROS 2 Python package that receives high-level commands from the
dashboard and runs them on the ROSMASTER A1.

| Item | What it is |
|---|---|
| `rosmaster_control/` | The Python code: `main.py` plus one script per action (see its README) |
| `launch/` | Starts rosbridge, this program and optionally the LiDAR and camera |
| `config/` | Settings: speed limits, timeouts, camera topics, stream rates |
| `resource/` | Marker file ROS 2 uses to find the package (do not edit) |
| `package.xml` | Package name, description and what it depends on |
| `setup.py`, `setup.cfg` | How `colcon build` installs it; makes the `main` executable |

Run it on its own (after building and sourcing):

```
ros2 run rosmaster_control main                 # commands from the dashboard
ros2 run rosmaster_control main --menu          # also a typed menu, for testing
ros2 launch rosmaster_control rosmaster_control.launch.py   # with rosbridge (what the service does)
```
