import collections
import json
import queue
import time

from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data

from geometry_msgs.msg import Twist
from sensor_msgs.msg import CompressedImage, Image, Imu, JointState, LaserScan, MagneticField
from std_msgs.msg import Bool, Float32, String

try:
    from yahboomcar_msgs.msg import ServoControl
except ImportError:  #Yahboom workspace not sourced: servo command (300) is refused
    ServoControl = None

from streamCamera import stream_camera
from streamLidar import stream_lidar
from publishStatus import publish_status


#All ROS 2 connections of the program live here:
#  - reads the Yahboom topics into robotData
#  - publishes /cmd_vel, /Buzzer, /Servo for the action scripts
#  - receives commands from the webserver on /dashboard/command and queues them for main.py
#  - publishes /dashboard/status, /dashboard/result, /dashboard/scan and camera JPEGs
class RosInterface(Node):

    PARAMETERS = {
        "max_linear": 0.5,               #m/s, hard limit for any motion
        "max_angular": 1.0,              #rad/s
        "max_move_distance": 5.0,        #m, longest single move (case 120)
        "command_timeout": 0.5,          #s, manual driving stops if not repeated
        "link_timeout": 1.5,             #s, no heartbeat from webserver = stop
        "status_rate": 5.0,              #Hz, /dashboard/status
        "scan_topic": "/scan",
        "scan_rate": 5.0,                #Hz, /dashboard/scan
        "scan_points": 360,
        "colour_topic": "/ascamera/camera_publisher/rgb0/image",
        "depth_topic": "/ascamera/camera_publisher/depth0/image_raw",
        "camera_rate": 5.0,              #Hz, JPEG frames
        "camera_width": 320,             #px, frames are shrunk to this width
        "jpeg_quality": 60,
        "depth_max_m": 4.0,              #m, depth colour scale
        "camera_request_timeout": 5.0,   #s, stop streaming if case 400 is not renewed
    }

    def __init__(self, status, commandQueue, stopEvent):
        super().__init__("rosmaster_control")

        for name, default in self.PARAMETERS.items():
            self.declare_parameter(name, default)

        self.status = status
        self.commandQueue = commandQueue
        self.stopEvent = stopEvent
        self.ServoControl = ServoControl
        self.warned = set()

        #Latest value and receive time of each Yahboom topic
        self.robotData = {"voltage": None, "edition": None, "vel_raw": None, "imu": None, "mag": None, "joints": None}
        self.receivedAt = {}
        self.stamps = {name: collections.deque(maxlen = 20) for name in ("lidar", "colour", "depth")}

        #Publishers to the robot
        self.cmdVelPublisher = self.create_publisher(Twist, "/cmd_vel", 10)
        self.buzzerPublisher = self.create_publisher(Bool, "/Buzzer", 10)
        self.servoPublisher = self.create_publisher(ServoControl, "/Servo", 10) if ServoControl else None

        #Publishers to the webserver
        self.statusPublisher = self.create_publisher(String, "/dashboard/status", 10)
        self.resultPublisher = self.create_publisher(String, "/dashboard/result", 10)
        self.scanPublisher = self.create_publisher(String, "/dashboard/scan", 10)
        self.colourPublisher = self.create_publisher(CompressedImage, "/dashboard/camera/colour/compressed", 2)
        self.depthPublisher = self.create_publisher(CompressedImage, "/dashboard/camera/depth/compressed", 2)

        #Subscriptions to the robot
        self.create_subscription(Float32, "/voltage", lambda m: self.store("voltage", round(m.data, 2)), 10)
        self.create_subscription(Float32, "/edition", lambda m: self.store("edition", round(m.data, 2)), 10)
        self.create_subscription(Twist, "/vel_raw", lambda m: self.store("vel_raw", {"x": m.linear.x, "wz": m.angular.z}), 10)
        self.create_subscription(Imu, "/imu/data_raw", self.on_imu, qos_profile_sensor_data)
        self.create_subscription(MagneticField, "/imu/mag", lambda m: self.store("mag", vector(m.magnetic_field)), qos_profile_sensor_data)
        self.create_subscription(JointState, "/joint_states", lambda m: self.store("joints", [{"name": n, "position": round(p, 4)} for n, p in zip(m.name, m.position)]), 10)
        self.create_subscription(LaserScan, self.param("scan_topic"), self.on_scan, qos_profile_sensor_data)
        self.create_subscription(Image, self.param("colour_topic"), lambda m: self.on_image(m, "colour"), qos_profile_sensor_data)
        self.create_subscription(Image, self.param("depth_topic"), lambda m: self.on_image(m, "depth"), qos_profile_sensor_data)

        #Subscription to the webserver
        self.create_subscription(String, "/dashboard/command", self.on_command, 20)

        self.create_timer(1.0 / self.param("status_rate"), lambda: publish_status(self))

    # ---------- helpers used by the action scripts
    def param(self, name):
        return self.get_parameter(name).value

    def store(self, name, value):
        self.robotData[name] = value
        self.receivedAt[name] = time.monotonic()

    def fresh(self, name, maxAge):
        #Latest value of a topic, or None if it is older than maxAge seconds
        if time.monotonic() - self.receivedAt.get(name, -1e9) > maxAge:
            return None
        return self.robotData[name]

    def driver_running(self):
        #/voltage only arrives while Ackman_driver_A1 is running
        return self.fresh("voltage", 3.0) is not None

    def sensor_rates(self):
        rates = {}
        for name, stamps in self.stamps.items():
            if len(stamps) < 2 or time.monotonic() - stamps[-1] > 3.0:
                rates[name + "Hz"] = 0.0
            else:
                rates[name + "Hz"] = round((len(stamps) - 1) / (stamps[-1] - stamps[0]), 1)
        return rates

    def warn_once(self, key, text):
        if key not in self.warned:
            self.warned.add(key)
            self.get_logger().warn(text)

    # ---------- callbacks
    def on_imu(self, message):
        self.store("imu", {"accel": vector(message.linear_acceleration), "gyro": vector(message.angular_velocity)})

    def on_scan(self, message):
        self.stamps["lidar"].append(time.monotonic())
        stream_lidar(self, message)

    def on_image(self, message, kind):
        self.stamps[kind].append(time.monotonic())
        stream_camera(self, message, kind)

    def on_command(self, message):
        #Every message from the webserver counts as a heartbeat
        self.status["lastHeartbeat"] = time.monotonic()

        try:
            command = json.loads(message.data)
            case = str(command["case"])
        except (ValueError, KeyError, TypeError):
            self.warn_once("bad-command", f"Ignored a command that is not valid JSON with a case: {message.data[:80]}")
            return

        if case == "hb":
            return

        #Stop acts at once, even while a move (case 120) is running in main.py
        if case == "110":
            self.stopEvent.set()

        command["case"] = case
        command["source"] = "webserver"
        command["receivedAt"] = time.monotonic()
        try:
            self.commandQueue.put_nowait(command)
        except queue.Full:
            self.warn_once("queue-full", "Command queue full, dropping commands")


def vector(v):
    return {"x": round(v.x, 3), "y": round(v.y, 3), "z": round(v.z, 3)}
