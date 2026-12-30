"""Stand-in for the Raspberry Pi: listens for commands and prints them.

Run this on any computer to test gesture_sender.py without the rover
(set PI_IP in gesture_sender.py to 127.0.0.1 when testing on one machine).
Like the real rover program, it treats 0.5 s of silence as STOP.
"""

import socket

HOST = "0.0.0.0"
PORT = 5005

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind((HOST, PORT))
sock.settimeout(0.5)

print(f"Listening on port {PORT}... (Ctrl+C to quit)")
last = None

try:
    while True:
        try:
            data, addr = sock.recvfrom(1024)
            text = data.decode().strip()
            cmd, speed = text.split(",")      # "FORWARD,2" -> "FORWARD", "2"
            speed = int(speed)
        except socket.timeout:
            cmd, speed = "STOP", 0            # watchdog
        except ValueError:
            continue                          # ignore a garbled message

        if (cmd, speed) != last:
            print(f"Command: {cmd}   Speed: {speed}")
            last = (cmd, speed)
except KeyboardInterrupt:
    print("Stopped.")
