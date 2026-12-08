#!/bin/bash
# Starts rosbridge + the rosmaster_control program (+ LiDAR and depth camera if set below).
# Used by rosmaster-control.service at boot. You can also run it by hand to test.
# See README.md in this folder.

# ---- Change these to match your Jetson ----
# Yahboom workspace (same line as in ~/start_ackman.sh).
# This package is cloned into that workspace's src folder and built there,
# so sourcing it loads both the Yahboom packages and rosmaster_control.
YAHBOOM_WS=/home/jetson/yahboomcar_ros2_ws/yahboomcar_ws/install/setup.bash
# Yahboom's library workspace: holds the depth camera driver (ascamera) and the LiDAR drivers (ydlidar_ros2_driver for the T-mini,
# sllidar_ros2 for the C1). Not part of YAHBOOM_WS, so it is sourced separately.
LIBRARY_WS=/home/jetson/yahboomcar_ros2_ws/software/library_ws/install/setup.bash
# Tailscale address of this Jetson (check with: tailscale ip -4)
TAILSCALE_IP=100.104.187.39

# LiDAR and depth camera launch files. Leave empty to not start them here.
# Find them with the steps in README.md ("Find the LiDAR and camera launch files").
# This robot has the Slamtec SLAM C1 LiDAR (confirmed 2026-12-08: ros2 launch sllidar_ros2 sllidar_c1_launch.py
# reports "health status OK" and scans at 10 Hz). It is NOT a T-mini: the T-mini driver
# (ydlidar_ros2_driver, ydlidar_launch.py) cannot talk to it and fails with "health code -1".
LIDAR_PACKAGE=sllidar_ros2
LIDAR_LAUNCH=sllidar_c1_launch.py
# Nuwa depth camera (Yahboom depth camera course): ros2 launch ascamera hp60c.launch.py
CAMERA_PACKAGE=ascamera
CAMERA_LAUNCH=hp60c.launch.py
# -------------------------------------------

# Same robot settings as ~/.bashrc and start_ackman.sh
export ROS_DOMAIN_ID=62
export ROBOT_TYPE=A1
export RPLIDAR_TYPE=c1
export CAMERA_TYPE=nuwa

source /opt/ros/humble/setup.bash
if [ -f "$LIBRARY_WS" ]; then source "$LIBRARY_WS"; fi
source "$YAHBOOM_WS"

ARGS="address:=$TAILSCALE_IP port:=9090"
if [ -n "$LIDAR_PACKAGE" ] && [ -n "$LIDAR_LAUNCH" ]; then
    ARGS="$ARGS lidar_package:=$LIDAR_PACKAGE lidar_launch:=$LIDAR_LAUNCH"
fi
if [ -n "$CAMERA_PACKAGE" ] && [ -n "$CAMERA_LAUNCH" ]; then
    ARGS="$ARGS camera_package:=$CAMERA_PACKAGE camera_launch:=$CAMERA_LAUNCH"
fi

exec ros2 launch rosmaster_control rosmaster_control.launch.py $ARGS
