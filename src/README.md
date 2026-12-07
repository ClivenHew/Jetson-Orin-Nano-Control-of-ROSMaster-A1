# src: ROS 2 source folder

What this folder is: the source folder of the ROS 2 workspace. `colcon build`, run in the
repository's top folder, builds every package in here and puts the result in `install/`.

| Folder | What it is |
|---|---|
| `rosmaster_control/` | The control program for the ROSMASTER A1 (see its README) |

`build/`, `install/` and `log/` are created by `colcon build` next to this folder and are not
stored on GitHub.
