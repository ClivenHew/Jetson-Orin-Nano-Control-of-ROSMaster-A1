"""ROSMASTER A1 control program for the Jetson Orin Nano.

Receives numbered commands from the webserver (dashboard) and runs one action per case,
in the same match/case layout as the Trimble S9 HP Linux main.py.
Each action and each data stream is in its own script in this folder.

Webserver -> robot:  /dashboard/command   std_msgs/String, JSON {"case": "120", ...}
Robot -> webserver:  /dashboard/status    std_msgs/String, JSON, 5 times a second
                     /dashboard/result    std_msgs/String, JSON, one per finished command
                     /dashboard/scan      std_msgs/String, JSON, LiDAR ranges
                     /dashboard/camera/colour/compressed, /dashboard/camera/depth/compressed  (JPEG)

Cases:
    0     Check the robot is ready (chassis driver and sensors)
    10    Wait for the next command
    100   Drive: {"linear": m/s, "angular": rad/s}. Must be repeated within 0.5 s
    110   Stop
    120   Move a distance: {"distance": m, "speed": m/s}
    200   Buzzer on
    210   Buzzer off
    300   Set servos: {"s1": 0-180, "s2": 0-100}
    400   Camera view: {"view": "colour" | "depth" | "off"}
    900   Print readings
    999   Restart (stop, clear queued commands, re-check the robot)
    1000  Exit program (local menu only)

Run:  ros2 run rosmaster_control main            (normal, commands from the webserver)
      ros2 run rosmaster_control main --menu     (also accept commands typed in this terminal)
"""
import os
import queue
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

#Keep the S9 HP style of importing each action script by its file name
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import rclpy
from rclpy.executors import MultiThreadedExecutor
from rclpy.utilities import remove_ros_args

from rosInterface import RosInterface
from logData import log_data
from publishResult import publish_result
from safetyWatchdog import safety_watchdog
from terminalMenu import terminal_menu
from checkRobotReady import check_robot_ready
from driveRobot import drive_robot
from stopRobot import stop_robot
from moveDistance import move_distance
from setBuzzer import set_buzzer
from setServos import set_servos
from setCameraView import set_camera_view
from printStatus import print_status

logFileName = str(
    Path.home()
    / "ROSMaster Logs"
    / f"ControlLog_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
)

#Shared state of the program. Read by publishStatus.py and safetyWatchdog.py.
status = {
    "state": "0",
    "mode": "idle",                 #idle / drive / move
    "linkOk": False,                #heartbeat from the webserver is arriving
    "localControl": False,          #started with --menu
    "driverRunning": False,
    "lastHeartbeat": -1e9,
    "lastDriveTime": 0.0,
    "command": {"linear": 0.0, "angular": 0.0},
    "moveProgress": None,
    "buzzer": False,
    "servos": None,
    "cameraView": "off",
    "cameraRequestTime": -1e9,
    "lastScanSent": 0.0,
    "lastFrameSent": 0.0,
    "lastResult": None
}


#Print, log and send the outcome of a command to the webserver
def report(rosInterface, command, outcome, message, logFile):
    if message is None:
        return
    print(message)
    log_data(f"Case {command.get('case')}: {message}", logFile)
    publish_result(rosInterface, command, outcome, message)


def main():
    localMenu = "--menu" in remove_ros_args(sys.argv)

    rclpy.init()
    commandQueue = queue.Queue(maxsize = 200)
    stopEvent = threading.Event()
    exitEvent = threading.Event()

    rosInterface = RosInterface(status, commandQueue, stopEvent)

    #ROS callbacks (topics, status, LiDAR, camera) run in a background thread
    executor = MultiThreadedExecutor()
    executor.add_node(rosInterface)
    spinThread = threading.Thread(target = executor.spin, daemon = True)
    spinThread.start()

    Path(logFileName).parent.mkdir(parents = True, exist_ok = True)

    with open(logFileName, "a", encoding = "utf-8") as logFile:
        print(f"Logging to: {logFileName}")
        log_data("ROSMASTER A1 control program started", logFile)

        #Safety watchdog in its own thread
        watchdogThread = threading.Thread(
            target = safety_watchdog,
            args = (rosInterface, stopEvent, exitEvent, logFile),
            daemon = True
        )
        watchdogThread.start()

        #Optional local menu
        if localMenu:
            status["localControl"] = True
            status["linkOk"] = True
            menuThread = threading.Thread(
                target = terminal_menu,
                args = (commandQueue, stopEvent, exitEvent),
                daemon = True
            )
            menuThread.start()

        state = "0"
        command = {}
        lastDriveError = 0.0

        try:
            #Start control loop
            while not exitEvent.is_set():
                status["state"] = state

                match state:
                    #Check the robot is ready
                    case "0":
                        outcome = check_robot_ready(rosInterface, logFile)

                        if outcome == True:
                            print("Robot ready.\n")
                        else:
                            print("Chassis driver not detected. Waiting for commands anyway.\n")

                        #Go to wait for commands
                        state = "10"

                    #Wait for the next command from the webserver (or the local menu)
                    case "10":
                        try:
                            command = commandQueue.get(timeout = 0.5)
                        except queue.Empty:
                            continue

                        #Drive commands that waited in the queue (e.g. during a move) are out of date
                        if command["case"] == "100" and time.monotonic() - command["receivedAt"] > rosInterface.param("command_timeout"):
                            continue

                        state = command["case"]

                    #Drive (manual driving from the dashboard)
                    case "100":
                        outcome, message = drive_robot(rosInterface,
                                                       linearSpeed = command.get("linear", 0.0),
                                                       steeringRate = command.get("angular", 0.0))

                        #Repeated 10 times a second: only report refusals, at most every 2 s
                        if outcome == False and time.monotonic() - lastDriveError > 2.0:
                            lastDriveError = time.monotonic()
                            report(rosInterface, command, outcome, message, logFile)

                        state = "10"

                    #Stop
                    case "110":
                        outcome, message = stop_robot(rosInterface)
                        stopEvent.clear()
                        report(rosInterface, command, outcome, message, logFile)
                        state = "10"

                    #Move a distance
                    case "120":
                        outcome, message = move_distance(rosInterface, stopEvent,
                                                         distance = command.get("distance", 0.0),
                                                         speed = command.get("speed", 0.2))
                        stopEvent.clear()
                        report(rosInterface, command, outcome, message, logFile)
                        state = "10"

                    #Buzzer on
                    case "200":
                        outcome, message = set_buzzer(rosInterface, on = True)
                        report(rosInterface, command, outcome, message, logFile)
                        state = "10"

                    #Buzzer off
                    case "210":
                        outcome, message = set_buzzer(rosInterface, on = False)
                        report(rosInterface, command, outcome, message, logFile)
                        state = "10"

                    #Set servos
                    case "300":
                        try:
                            outcome, message = set_servos(rosInterface,
                                                          s1 = command.get("s1"),
                                                          s2 = command.get("s2"))
                        except (TypeError, ValueError):
                            outcome, message = False, "Servo values must be whole numbers"
                        report(rosInterface, command, outcome, message, logFile)
                        state = "10"

                    #Camera view streamed to the webserver
                    case "400":
                        outcome, message = set_camera_view(rosInterface, view = command.get("view", "off"))
                        report(rosInterface, command, outcome, message, logFile)
                        state = "10"

                    #Print readings
                    case "900":
                        outcome, message = print_status(rosInterface, logFile)
                        report(rosInterface, command, outcome, message, logFile)
                        state = "10"

                    #Restart: stop, clear queued commands and re-check the robot
                    case "999":
                        stop_robot(rosInterface)
                        while not commandQueue.empty():
                            commandQueue.get_nowait()
                        status["cameraView"] = "off"
                        stopEvent.clear()
                        report(rosInterface, command, True, "Restarted", logFile)
                        state = "0"

                    #Exit program (local menu only; the webserver cannot shut the robot program down)
                    case "1000":
                        if command.get("source") == "menu":
                            print("Exiting program.")
                            log_data("Exit requested from local menu", logFile)
                            exitEvent.set()
                        else:
                            report(rosInterface, command, False, "Exit is only allowed from the local menu", logFile)
                            state = "10"

                    #Unknown command
                    case _:
                        report(rosInterface, command, False, f"Unknown command case {state}", logFile)
                        state = "10"

        except KeyboardInterrupt:
            print("\nCtrl+C pressed. Stopping the robot.")

        finally:
            exitEvent.set()
            stop_robot(rosInterface)
            log_data("ROSMASTER A1 control program stopped", logFile)
            executor.shutdown()
            rosInterface.destroy_node()
            if rclpy.ok():
                rclpy.shutdown()


if __name__ == "__main__":
    main()
