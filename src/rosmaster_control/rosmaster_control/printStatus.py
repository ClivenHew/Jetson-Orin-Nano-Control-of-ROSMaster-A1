from logData import log_data


#Case "900": print and log the current robot readings (same idea as menu 900 on the S9 HP).
def print_status(rosInterface, logFile):
    status = rosInterface.status
    data = rosInterface.robotData
    sensors = rosInterface.sensor_rates()

    lines = [
        "--- ROSMASTER A1 Readings ---",
        f"Mode: {status['mode']}",
        f"Link to webserver: {'OK' if status['linkOk'] else 'LOST'}",
        f"Chassis driver: {'running' if rosInterface.driver_running() else 'not running'}",
        f"Voltage: {data['voltage']} V",
        f"Firmware: {data['edition']}",
        f"Speed: {data['vel_raw']}",
        f"IMU: {data['imu']}",
        f"Magnetometer: {data['mag']}",
        f"LiDAR: {sensors['lidarHz']:.1f} Hz, colour camera: {sensors['colourHz']:.1f} Hz, depth camera: {sensors['depthHz']:.1f} Hz",
        f"Camera view streamed: {status['cameraView']}",
    ]

    for line in lines:
        print(line)
        log_data(line, logFile)

    return True, "Readings printed to the robot log"
