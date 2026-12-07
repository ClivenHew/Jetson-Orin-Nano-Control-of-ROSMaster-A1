import json
import math
import time

from std_msgs.msg import String


#Publish a light version of the LiDAR scan for the webserver on /dashboard/scan.
#Called for every /scan message; sends at most scan_rate times a second, with
#scan_points ranges rounded to centimetres. Invalid ranges are sent as null.
def stream_lidar(rosInterface, scanMessage):
    status = rosInterface.status
    now = time.monotonic()

    if now - status["lastScanSent"] < 1.0 / rosInterface.param("scan_rate"):
        return

    status["lastScanSent"] = now
    ranges = list(scanMessage.ranges)
    points = max(1, rosInterface.param("scan_points"))
    step = max(1, len(ranges) // points)

    compact = []
    for value in ranges[::step]:
        if math.isfinite(value) and scanMessage.range_min <= value <= scanMessage.range_max:
            compact.append(round(value, 2))
        else:
            compact.append(None)

    data = {
        "t": time.time(),
        "angle_min": scanMessage.angle_min,
        "angle_increment": scanMessage.angle_increment * step,
        "range_max": scanMessage.range_max,
        "ranges": compact
    }
    rosInterface.scanPublisher.publish(String(data = json.dumps(data)))
