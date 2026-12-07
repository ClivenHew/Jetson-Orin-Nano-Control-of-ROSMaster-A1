import json
import time

from std_msgs.msg import String


#Publish the robot's state for the webserver on /dashboard/status (status_rate times a second).
#This is the only telemetry the webserver reads.
def publish_status(rosInterface):
    status = rosInterface.status
    data = rosInterface.robotData

    velocity = rosInterface.fresh("vel_raw", 2.0)
    imu = rosInterface.fresh("imu", 2.0)
    mag = rosInterface.fresh("mag", 2.0)
    joints = rosInterface.fresh("joints", 5.0)

    message = {
        "t": time.time(),
        "state": status["state"],
        "mode": status["mode"],
        "linkOk": status["linkOk"],
        "driverRunning": rosInterface.driver_running(),
        "voltage": data["voltage"] if rosInterface.driver_running() else None,
        "edition": data["edition"],
        "vel": velocity,
        "imu": imu,
        "mag": mag,
        "joints": joints,
        "sensors": rosInterface.sensor_rates(),
        "cameraView": status["cameraView"],
        "command": status["command"],
        "moveProgress": status["moveProgress"],
        "buzzer": status["buzzer"],
        "servos": status["servos"],
        "servoAvailable": rosInterface.servoPublisher is not None,
        "limits": {
            "maxLinear": rosInterface.param("max_linear"),
            "maxAngular": rosInterface.param("max_angular"),
            "maxMoveDistance": rosInterface.param("max_move_distance")
        },
        "lastResult": status["lastResult"]
    }
    rosInterface.statusPublisher.publish(String(data = json.dumps(message)))
