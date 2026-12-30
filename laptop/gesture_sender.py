"""Laptop side of the gesture-guided rover.

Reads the webcam, recognises hand gestures with MediaPipe, and sends
"COMMAND,SPEED" messages over UDP to the Raspberry Pi. Press q to quit.
"""

from collections import deque
import socket
import cv2
import mediapipe as mp

# ---- network settings ----
PI_IP = "172.20.10.2"      # IP address of the Raspberry Pi on your network; change to yours
PORT = 5005
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

# ---- gesture settings ----
mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils
TIPS = [8, 12, 16, 20]
PIPS = [6, 10, 14, 18]
COMMANDS = {0: "STOP", 1: "FORWARD", 2: "REVERSE", 3: "LEFT", 4: "RIGHT"}
SPEED_NAMES = {0: "-", 1: "SLOW", 2: "MEDIUM", 3: "FAST"}
HISTORY = 5
LOST_LIMIT = 8                     # frames without a hand before we stop

def count_fingers(hand):
    lm = hand.landmark
    return sum(1 for tip, pip in zip(TIPS, PIPS) if lm[tip].y < lm[pip].y)

def speed_zone(hand):
    y = hand.landmark[9].y
    if y < 0.33:
        return 3
    elif y < 0.66:
        return 2
    return 1

def send(cmd, speed):
    sock.sendto(f"{cmd},{speed}".encode(), (PI_IP, PORT))

history = deque(maxlen=HISTORY)
stable = (0, 0)                    # (finger count, speed zone)
lost = 0                           # how many frames in a row had no hand

cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
if not cap.isOpened():
    raise SystemExit("Could not open webcam")

with mp_hands.Hands(max_num_hands=1,
                    min_detection_confidence=0.7,
                    min_tracking_confidence=0.6) as hands:
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        frame = cv2.flip(frame, 1)
        h, w = frame.shape[:2]
        result = hands.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))

        for frac in (0.33, 0.66):
            cv2.line(frame, (0, int(h * frac)), (w, int(h * frac)), (255, 200, 0), 1)

        if result.multi_hand_landmarks:
            lost = 0
            hand = result.multi_hand_landmarks[0]
            mp_draw.draw_landmarks(frame, hand, mp_hands.HAND_CONNECTIONS)
            history.append((count_fingers(hand), speed_zone(hand)))
            if len(history) == HISTORY and len(set(history)) == 1:
                stable = history[0]
        else:
            lost += 1
            if lost > LOST_LIMIT:      # hand really gone, so stop
                history.clear()
                stable = (0, 0)

        fingers, zone = stable
        cmd = COMMANDS[fingers]
        speed = 0 if cmd == "STOP" else zone      # a fist has no speed
        send(cmd, speed)

        cv2.putText(frame, f"{cmd}  speed {speed} ({SPEED_NAMES[speed]})", (20, 50),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 0), 3)
        cv2.imshow("Gesture sender", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

send("STOP", 0)
cap.release()
cv2.destroyAllWindows()
