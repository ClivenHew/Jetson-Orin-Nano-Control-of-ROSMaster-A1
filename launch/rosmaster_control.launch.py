"""Starts everything the dashboard needs on the ROSMASTER A1:
  - rosbridge (WebSocket on the Tailscale address, port 9090) = the link to the webserver
  - rosmaster_control main.py
  - optionally the LiDAR and depth camera launch files from the Yahboom workspace

The Yahboom chassis driver (Ackman_driver_A1) keeps running from its own ackman.service.

Example:
  ros2 launch rosmaster_control rosmaster_control.launch.py address:=100.104.187.39 \
      lidar_package:=<pkg> lidar_launch:=<file.launch.py> camera_package:=<pkg> camera_launch:=<file.launch.py>
"""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import AnyLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution, PythonExpression
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def optional_include(packageArg, fileArg):
    #Included only when both the package and the launch file name are given
    given = PythonExpression(["'", LaunchConfiguration(packageArg), "' != '' and '", LaunchConfiguration(fileArg), "' != ''"])
    return IncludeLaunchDescription(
        AnyLaunchDescriptionSource(PathJoinSubstitution([
            FindPackageShare(LaunchConfiguration(packageArg)), "launch", LaunchConfiguration(fileArg)
        ])),
        condition = IfCondition(given)
    )


def generate_launch_description():
    config = PathJoinSubstitution([FindPackageShare("rosmaster_control"), "config", "rosmaster_control.yaml"])

    return LaunchDescription([
        DeclareLaunchArgument("address", default_value = "100.104.187.39", description = "Tailscale IP of this Jetson"),
        DeclareLaunchArgument("port", default_value = "9090"),
        DeclareLaunchArgument("lidar_package", default_value = ""),
        DeclareLaunchArgument("lidar_launch", default_value = ""),
        DeclareLaunchArgument("camera_package", default_value = ""),
        DeclareLaunchArgument("camera_launch", default_value = ""),

        #Link to the webserver
        IncludeLaunchDescription(
            AnyLaunchDescriptionSource(PathJoinSubstitution([
                FindPackageShare("rosbridge_server"), "launch", "rosbridge_websocket_launch.xml"
            ])),
            launch_arguments = {
                "address": LaunchConfiguration("address"),
                "port": LaunchConfiguration("port"),
            }.items()
        ),

        #Sensors
        optional_include("lidar_package", "lidar_launch"),
        optional_include("camera_package", "camera_launch"),

        #Control program
        Node(
            package = "rosmaster_control",
            executable = "main",
            name = "rosmaster_control",
            parameters = [config],
            output = "screen",
            emulate_tty = True
        ),
    ])
