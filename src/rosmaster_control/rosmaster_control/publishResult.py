import json
import time

from std_msgs.msg import String


#Tell the webserver how a command ended. It appears in the dashboard's alerts / audit log.
def publish_result(rosInterface, command, outcome, message):
    result = {
        "t": time.time(),
        "id": command.get("id"),
        "case": command.get("case"),
        "ok": bool(outcome),
        "message": message
    }

    rosInterface.status["lastResult"] = result
    rosInterface.resultPublisher.publish(String(data = json.dumps(result)))
