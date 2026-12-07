#Case "300": move the two servos. S1 0-180, S2 0-100 (Yahboom limits).
def set_servos(rosInterface, s1, s2):
    if rosInterface.servoPublisher is None:
        return False, "yahboomcar_msgs not found. Source the Yahboom workspace before starting"

    if rosInterface.driver_running() == False:
        return False, "Chassis driver is not running"

    s1 = int(s1)
    s2 = int(s2)

    if not (0 <= s1 <= 180 and 0 <= s2 <= 100):
        return False, "Servo range: S1 0-180, S2 0-100"

    message = rosInterface.ServoControl()
    message.s1 = s1
    message.s2 = s2
    rosInterface.servoPublisher.publish(message)
    rosInterface.status["servos"] = {"s1": s1, "s2": s2}
    return True, f"Servos set to S1 {s1}, S2 {s2}"
