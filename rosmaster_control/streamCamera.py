import time

import numpy as np

try:
    import cv2
except ImportError:  #python3-opencv missing: camera streaming is switched off
    cv2 = None

from sensor_msgs.msg import CompressedImage


#Convert a ROS Image into a small JPEG and publish it for the webserver.
#  kind "colour" -> /dashboard/camera/colour/compressed
#  kind "depth"  -> /dashboard/camera/depth/compressed (coloured: near = red, far = blue)
#Only the view the dashboard asked for (case "400") is sent, at most camera_rate times a second.
def stream_camera(rosInterface, imageMessage, kind):
    status = rosInterface.status
    now = time.monotonic()

    if cv2 is None:
        return

    #Nobody watching, or the request was not renewed: send nothing
    if status["cameraView"] != kind:
        return
    if now - status["cameraRequestTime"] > rosInterface.param("camera_request_timeout"):
        status["cameraView"] = "off"
        return

    if now - status["lastFrameSent"] < 1.0 / rosInterface.param("camera_rate"):
        return

    image = image_to_array(imageMessage)
    if image is None:
        rosInterface.warn_once(f"camera-{imageMessage.encoding}", f"Unsupported image encoding: {imageMessage.encoding}")
        return

    if kind == "depth":
        image = colourise_depth(image, imageMessage.encoding, rosInterface.param("depth_max_m"))

    #Shrink to camera_width pixels wide to keep the 4G data use low
    width = rosInterface.param("camera_width")
    if image.shape[1] > width:
        height = int(image.shape[0] * width / image.shape[1])
        image = cv2.resize(image, (width, height), interpolation = cv2.INTER_AREA)

    ok, jpeg = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, rosInterface.param("jpeg_quality")])
    if not ok:
        return

    message = CompressedImage()
    message.header = imageMessage.header
    message.format = "jpeg"
    message.data = jpeg.tobytes()

    publisher = rosInterface.colourPublisher if kind == "colour" else rosInterface.depthPublisher
    publisher.publish(message)
    status["lastFrameSent"] = now


#ROS Image -> numpy array (BGR for colour, raw values for depth). None if the encoding is unknown.
def image_to_array(imageMessage):
    encoding = imageMessage.encoding.lower()
    height, width, step = imageMessage.height, imageMessage.width, imageMessage.step
    raw = np.frombuffer(bytes(imageMessage.data), dtype = np.uint8)

    if encoding in ("bgr8", "rgb8"):
        image = raw.reshape(height, step)[:, :width * 3].reshape(height, width, 3)
        return image if encoding == "bgr8" else image[:, :, ::-1].copy()

    if encoding in ("mono8", "8uc1"):
        return raw.reshape(height, step)[:, :width].copy()

    if encoding in ("16uc1", "mono16"):
        return raw.reshape(height, step).view(np.uint16)[:, :width].copy()

    if encoding == "32fc1":
        return raw.reshape(height, step).view(np.float32)[:, :width].copy()

    if encoding in ("yuv422", "uyvy", "yuyv", "yuv422_yuy2"):
        packed = raw.reshape(height, step)[:, :width * 2].reshape(height, width, 2)
        code = cv2.COLOR_YUV2BGR_UYVY if encoding in ("yuv422", "uyvy") else cv2.COLOR_YUV2BGR_YUYV
        return cv2.cvtColor(packed, code)

    return None


#Depth in mm (16UC1) or m (32FC1) -> colour image. 0 / invalid = black.
def colourise_depth(depth, encoding, depthMaxM):
    metres = depth.astype(np.float32)
    if encoding.lower() in ("16uc1", "mono16"):
        metres = metres / 1000.0

    valid = np.isfinite(metres) & (metres > 0)
    scaled = np.zeros(metres.shape, dtype = np.uint8)
    scaled[valid] = (255 - np.clip(metres[valid] / depthMaxM, 0, 1) * 255).astype(np.uint8)

    coloured = cv2.applyColorMap(scaled, cv2.COLORMAP_JET)
    coloured[~valid] = 0
    return coloured
