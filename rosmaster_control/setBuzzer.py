from std_msgs.msg import Bool


#Case "200" (on) and "210" (off): switch the buzzer.
def set_buzzer(rosInterface, on):
    if rosInterface.driver_running() == False:
        return False, "Chassis driver is not running"

    rosInterface.buzzerPublisher.publish(Bool(data = bool(on)))
    rosInterface.status["buzzer"] = bool(on)
    return True, "Buzzer on" if on else "Buzzer off"
