#!/bin/bash
# Starts rosbridge + the rosmaster_control program (+ LiDAR and depth camera if set below).
# Used by rosmaster-control.service at boot. You can also run it by hand to test.
# See README.md in this folder.

# ---- Change these to match your Jetson ----
# Yahboom workspace (same line as in ~/start_ackman.sh)
YAHBOOM_WS=/home/jetson/yahboomcar_ros2_ws/yahboomcar_ws/install/setup.bash
# This repository's workspace (where you ran colcon build)
CONTROL_WS=/home/jetson/Jetson-Orin-Nano-Control-of-ROSMaster-A1/install/setup.bash
# Tailscale address of this Jetson (check with: tailscale ip -4)
TAILSCALE_IP=100.104.187.39

# LiDAR and depth camera launch files. Leave empty to not start them here.
# Find them with the steps in README.md ("Find the LiDAR and camera launch files").
LIDAR_PACKAGE=
LIDAR_LAUNCH=
CAMERA_PACKAGE=
CAMERA_LAUNCH=
# -------------------------------------------

# Same robot settings as ~/.bashrc and start_ackman.sh
export ROS_DOMAIN_ID=62
export ROBOT_TYPE=A1
export RPLIDAR_TYPE=tmini
export CAMERA_TYPE=nuwa

source /opt/ros/humble/setup.bash
source "$YAHBOOM_WS"
source "$CONTROL_WS"

ARGS="address:=$TAILSCALE_IP port:=9090"
if [ -n "$LIDAR_PACKAGE" ] && [ -n "$LIDAR_LAUNCH" ]; then
    ARGS="$ARGS lidar_package:=$LIDAR_PACKAGE lidar_launch:=$LIDAR_LAUNCH"
fi
if [ -n "$CAMERA_PACKAGE" ] && [ -n "$CAMERA_LAUNCH" ]; then
    ARGS="$ARGS camera_package:=$CAMERA_PACKAGE camera_launch:=$CAMERA_LAUNCH"
fi

exec ros2 launch rosmaster_control rosmaster_control.launch.py $ARGS
