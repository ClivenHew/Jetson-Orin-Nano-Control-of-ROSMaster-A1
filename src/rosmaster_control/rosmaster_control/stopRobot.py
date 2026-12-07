import time

from geometry_msgs.msg import Twist


#Case "110": stop all motion now. Also used by the safety watchdog.
def stop_robot(rosInterface):
    status = rosInterface.status

    #Publish zero a few times so a single lost message cannot leave the robot moving
    for _ in range(3):
        rosInterface.cmdVelPublisher.publish(Twist())
        time.sleep(0.02)

    status["mode"] = "idle"
    status["command"] = {"linear": 0.0, "angular": 0.0}
    return True, "Robot stopped"
