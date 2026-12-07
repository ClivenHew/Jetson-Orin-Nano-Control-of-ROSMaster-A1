import time

from geometry_msgs.msg import Twist

from stopRobot import stop_robot


#Case "120": drive straight for a set distance (metres, negative = reverse) at a set speed.
#Runs on the robot using its own wheel speed (/vel_raw), so it finishes even if the 4G link is slow.
#Stops early on a stop command (110), link loss, missing speed data or timeout.
def move_distance(rosInterface, stopEvent, distance, speed):
    status = rosInterface.status

    if status["linkOk"] == False:
        return False, "No link to the webserver"

    if rosInterface.driver_running() == False:
        return False, "Chassis driver is not running"

    distance = float(distance)
    speed = abs(float(speed))
    maxLinear = rosInterface.param("max_linear")
    maxDistance = rosInterface.param("max_move_distance")

    if distance == 0.0 or speed == 0.0:
        return False, "Distance and speed must not be zero"

    if abs(distance) > maxDistance:
        return False, f"Distance is limited to {maxDistance:.1f} m"

    speed = min(speed, maxLinear)
    direction = 1.0 if distance > 0 else -1.0
    timeout = abs(distance) / speed * 2.0 + 3.0

    stopEvent.clear()
    status["mode"] = "move"
    status["command"] = {"linear": direction * speed, "angular": 0.0}

    travelled = 0.0
    startTime = time.monotonic()
    lastTime = startTime
    twist = Twist()
    twist.linear.x = direction * speed

    try:
        while True:
            now = time.monotonic()

            #Stop conditions
            if stopEvent.is_set():
                return False, f"Move cancelled after {travelled:.2f} m"

            if status["linkOk"] == False:
                return False, f"Move stopped: link to webserver lost after {travelled:.2f} m"

            if now - startTime > timeout:
                return False, f"Move timed out after {travelled:.2f} m"

            velocity = rosInterface.fresh("vel_raw", 0.5)
            if velocity is None and now - startTime > 1.0:
                return False, "Move stopped: no wheel speed data (/vel_raw)"

            #Integrate the measured forward speed
            if velocity is not None:
                travelled += abs(velocity["x"]) * (now - lastTime)
            lastTime = now
            status["moveProgress"] = travelled

            if travelled >= abs(distance):
                return True, f"Moved {direction * travelled:.2f} m"

            rosInterface.cmdVelPublisher.publish(twist)
            time.sleep(0.05)

    finally:
        stop_robot(rosInterface)
        status["moveProgress"] = None
