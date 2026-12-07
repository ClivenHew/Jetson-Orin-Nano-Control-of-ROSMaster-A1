import time


#Case "400": choose which camera image is streamed to the webserver: "colour", "depth" or "off".
#The dashboard repeats this every 2 s while someone is watching. streamCamera.py stops
#streaming by itself when the request is not renewed, to save 4G data.
def set_camera_view(rosInterface, view):
    if view not in ("colour", "depth", "off"):
        return False, "Camera view must be colour, depth or off"

    status = rosInterface.status
    changed = status["cameraView"] != view
    status["cameraView"] = view
    status["cameraRequestTime"] = time.monotonic()
    return True, f"Camera view: {view}" if changed else None
