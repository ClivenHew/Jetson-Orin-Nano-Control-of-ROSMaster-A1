from datetime import datetime


#Write one timestamped line to the log file (same format as the S9 HP scripts)
def log_data(message, logFile):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
    logFile.write(f"[{timestamp}] {message}\n")
    logFile.flush()
