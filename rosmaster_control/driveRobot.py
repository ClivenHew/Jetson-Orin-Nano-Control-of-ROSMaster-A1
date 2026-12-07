import time

from geometry_msgs.msg import Twist


#Case "100": drive at a speed and steering rate chosen on the dashboard (manual driving).
#The dashboard repeats this command 10 times a second while a key is held.
#safetyWatchdog.py stops the robot if the repeats stop for longer than commandTimeout.
def drive_robot(rosInterface, linearSpeed, steeringRate):
    status = rosInterface.status

    if status["linkOk"] == False:
        return False, "No link to the webserver"

    if rosInterface.driver_running() == False:
        return False, "Chassis driver is not running"

    if status["mode"] == "move":
        return False, "A move command is running. Send stop (110) first"

    maxLinear = rosInterface.param("max_linear")
    maxAngular = rosInterface.param("max_angular")

    #Enforce the speed limits on the robot, whatever the dashboard asked for
    linearSpeed = max(-maxLinear, min(maxLinear, float(linearSpeed)))
    steeringRate = max(-maxAngular, min(maxAngular, float(steeringRate)))

    twist = Twist()
    twist.linear.x = linearSpeed
    twist.angular.z = steeringRate
    rosInterface.cmdVelPublisher.publish(twist)

    status["lastDriveTime"] = time.monotonic()
    status["command"] = {"linear": linearSpeed, "angular": steeringRate}
    status["mode"] = "drive" if (linearSpeed != 0.0 or steeringRate != 0.0) else "idle"
    return True, f"Driving {linearSpeed:.2f} m/s, steering {steeringRate:.2f} rad/s"
