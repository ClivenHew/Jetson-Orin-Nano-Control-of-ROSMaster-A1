import time

from logData import log_data
from stopRobot import stop_robot


#Runs in its own thread for as long as the program runs, 20 times a second.
#  1. Manual driving (case 100) must be repeated within command_timeout, otherwise stop.
#  2. The webserver sends a heartbeat 4 times a second. No heartbeat for link_timeout
#     (4G drop, server down, browser closed) = stop and refuse motion until it returns.
#This runs on the robot, so it works even when the network does not.
def safety_watchdog(rosInterface, stopEvent, exitEvent, logFile):
    status = rosInterface.status

    while not exitEvent.is_set():
        now = time.monotonic()

        #Link check (skipped when driving from the local terminal menu)
        if status["localControl"] == False:
            linkAlive = now - status["lastHeartbeat"] < rosInterface.param("link_timeout")

            if status["linkOk"] and not linkAlive:
                status["linkOk"] = False
                stopEvent.set()
                stop_robot(rosInterface)
                log_data("Link to webserver lost. Robot stopped", logFile)
                print("Link to webserver lost. Robot stopped.")

            elif not status["linkOk"] and linkAlive:
                status["linkOk"] = True
                log_data("Link to webserver restored", logFile)
                print("Link to webserver restored.")

        #Manual driving timeout
        if status["mode"] == "drive" and now - status["lastDriveTime"] > rosInterface.param("command_timeout"):
            stop_robot(rosInterface)
            log_data("Drive commands stopped arriving. Robot stopped", logFile)

        time.sleep(0.05)
