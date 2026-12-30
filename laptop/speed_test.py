"""Shows the three speed bands and the detected gesture on screen (no network).

Useful for checking the camera view and where the speed zones are. Press q to quit.
"""

import cv2
import mediapipe as mp

mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils

TIPS = [8, 12, 16, 20]
PIPS = [6, 10, 14, 18]
COMMANDS = {0: "STOP", 1: "FORWARD", 2: "REVERSE", 3: "LEFT", 4: "RIGHT"}
SPEED_NAMES = {1: "SLOW", 2: "MEDIUM", 3: "FAST"}

def count_fingers(hand):
    lm = hand.landmark
    return sum(1 for tip, pip in zip(TIPS, PIPS) if lm[tip].y < lm[pip].y)

def speed_zone(hand):
    y = hand.landmark[9].y        # palm centre; 0.0 = top of frame, 1.0 = bottom
    if y < 0.33:
        return 3                  # high hand = fast
    elif y < 0.66:
        return 2                  # middle = medium
    else:
        return 1                  # low hand = slow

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

        # draw the two lines that split the view into 3 bands
        for frac in (0.33, 0.66):
            cv2.line(frame, (0, int(h * frac)), (w, int(h * frac)), (255, 200, 0), 1)
        cv2.putText(frame, "FAST", (w - 90, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 200, 0), 2)
        cv2.putText(frame, "MEDIUM", (w - 110, int(h * 0.33) + 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 200, 0), 2)
        cv2.putText(frame, "SLOW", (w - 90, int(h * 0.66) + 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 200, 0), 2)

        label = "NO HAND"
        if result.multi_hand_landmarks:
            hand = result.multi_hand_landmarks[0]
            mp_draw.draw_landmarks(frame, hand, mp_hands.HAND_CONNECTIONS)
            n = count_fingers(hand)
            z = speed_zone(hand)
            label = f"{COMMANDS[n]} | speed {z} ({SPEED_NAMES[z]})"

        cv2.putText(frame, label, (20, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)
        cv2.imshow("Speed test", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

cap.release()
cv2.destroyAllWindows()
