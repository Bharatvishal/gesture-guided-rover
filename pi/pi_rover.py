"""Raspberry Pi side of the gesture-guided rover.

Listens for "COMMAND,SPEED" UDP messages from the laptop and drives an L298N
motor driver (direction pins plus PWM speed). Safety features:
- stops if no message arrives for 0.5 s (watchdog)
- slows down and stops for obstacles ahead (HC-SR04); only FORWARD is blocked
- small right-side power trim to help the rover drive straight at slow and medium speed
"""
import socket
from collections import deque
from time import sleep, monotonic
from gpiozero import OutputDevice, PWMOutputDevice, DistanceSensor

IN1, IN2 = OutputDevice(17), OutputDevice(27)    # left side
IN3, IN4 = OutputDevice(22), OutputDevice(23)    # right side
ENA = PWMOutputDevice(12, frequency=1000)
ENB = PWMOutputDevice(13, frequency=1000)
sensor = DistanceSensor(echo=6, trigger=5, max_distance=2.0, queue_len=1)

SPEEDS = {0: 0.0, 1: 0.35, 2: 0.5, 3: 0.65}
STOP_DIST = 0.40      # metres: brake and stop here
RIGHT_BOOST = 1.10    # straight-line trim, slow and medium only
SLOW_START = 1.50     # metres: start easing down from here
MIN_SPEED = 0.35      # crawl speed; the motors stall below this
MOVES = {"FORWARD": (1, 1), "REVERSE": (-1, -1), "LEFT": (-1, 1), "RIGHT": (1, -1)}

def side(a, b, en, direction, speed):
    a.value = 1 if direction > 0 else 0
    b.value = 1 if direction < 0 else 0
    en.value = speed if direction else 0

def stop():
    side(IN1, IN2, ENA, 0, 0)
    side(IN3, IN4, ENB, 0, 0)

def brake():
    for p in (IN1, IN2, IN3, IN4):
        p.on()
    ENA.value = 1
    ENB.value = 1
    sleep(0.25)
    stop()

def limit_speed(spd, dist):
    if dist >= SLOW_START:
        return spd
    factor = max(0.0, (dist - STOP_DIST) / (SLOW_START - STOP_DIST))
    return min(spd, max(MIN_SPEED, spd * factor))

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind(("0.0.0.0", 5005))
sock.settimeout(0.5)
print("Rover ready. Ctrl+C to quit.", flush=True)
blocked = False
history = deque(maxlen=4)
last_print = 0.0

try:
    while True:
        try:
            data, _ = sock.recvfrom(1024)
            cmd, lvl = data.decode().strip().split(",")
            level = int(lvl)
            spd = SPEEDS.get(level, 0.0)
        except socket.timeout:
            stop(); blocked = False; history.clear(); continue   # watchdog
        except ValueError:
            continue

        if cmd not in MOVES or spd == 0:
            stop(); blocked = False; history.clear(); continue

        if cmd != "FORWARD":
            history.clear()

        if cmd == "FORWARD":
            history.append(sensor.distance)
            dist = min(history)          # closest of the last few readings
            if dist < STOP_DIST:
                if not blocked:
                    print(f"OBSTACLE detected at {dist*100:.0f} cm (level {level})", flush=True)
                    brake()
                    blocked = True
                else:
                    stop()
                continue
            new_spd = limit_speed(spd, dist)
            if dist < SLOW_START and monotonic() - last_print > 0.25:
                print(f"APPROACH level={level} dist={dist*100:.0f}cm power={new_spd:.2f}", flush=True)
                last_print = monotonic()
            spd = new_spd

        blocked = False
        left, right = MOVES[cmd]
        side(IN1, IN2, ENA, left, spd)
        trim = RIGHT_BOOST if cmd in ("FORWARD", "REVERSE") and level in (1, 2) else 1.0
        side(IN3, IN4, ENB, right, min(1.0, spd * trim))
except KeyboardInterrupt:
    pass
finally:
    stop()
