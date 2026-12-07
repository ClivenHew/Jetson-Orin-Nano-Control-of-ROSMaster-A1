import time

from logData import log_data


#Case "0": wait for the Yahboom chassis driver (/driver_node) to publish /voltage
#and report which sensors are streaming.
def check_robot_ready(rosInterface, logFile, timeout = 10.0):
    status = rosInterface.status
    startTime = time.monotonic()

    while time.monotonic() - startTime < timeout:
        if rosInterface.driver_running():
            break
        time.sleep(0.2)

    status["driverRunning"] = rosInterface.driver_running()

    if status["driverRunning"] == False:
        log_data("Chassis driver not detected (no /voltage). Drive commands will be refused.", logFile)
        return False

    #Give the sensors a moment to deliver their first messages
    time.sleep(1.0)
    sensors = rosInterface.sensor_rates()
    log_data(
        f"Chassis driver running. Voltage {rosInterface.robotData['voltage']:.2f} V. "
        f"LiDAR {sensors['lidarHz']:.1f} Hz, colour {sensors['colourHz']:.1f} Hz, depth {sensors['depthHz']:.1f} Hz",
        logFile
    )
    return True
