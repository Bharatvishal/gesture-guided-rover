# Gesture-Guided Rover

A small four-wheel rover you drive with hand gestures. A laptop webcam tracks your hand with MediaPipe, simple rules turn the gesture into a direction and a speed, and the command is sent over Wi-Fi to a Raspberry Pi that drives the motors and stops for obstacles.

## Features

- Five gestures: stop, forward, reverse, left, right
- Three speed levels, chosen by how high you hold your hand
- Obstacle detection with an ultrasonic sensor: the rover slows down, brakes and stops
- Fail-safes: it stops if your hand leaves the camera view or if no command arrives for 0.5 s
- Runs on a laptop and a Raspberry Pi 4, with no cloud or special hardware for the vision

## Demo

![Gesture recognition: stop, forward, reverse, left, right](gestures.png)

Camera view from `laptop/speed_test.py`. The red dots are MediaPipe's 21 hand landmarks, the green text is the detected command and speed band, and the blue lines mark the three speed bands. In the rover itself, a fist always means speed 0.

## How it works

```
Webcam -> MediaPipe Hands -> gesture rules -> UDP over Wi-Fi -> Raspberry Pi -> L298N -> 4 DC motors
                                                                      ^
                                                          HC-SR04 ultrasonic sensor
```

The laptop does all the vision. The Pi never sees an image: it receives a short text message such as `FORWARD,2`, sets the motor pins, and reads the distance sensor.

| Gesture (one hand, thumb ignored) | Command |
|---|---|
| Fist | STOP |
| 1 finger | FORWARD |
| 2 fingers | REVERSE |
| 3 fingers | LEFT (pivot turn) |
| 4 fingers | RIGHT (pivot turn) |

**Speed:** the camera view is split into three horizontal bands. A low hand gives level 1, a middle hand level 2 and a high hand level 3, which set the motor PWM to 0.35, 0.50 and 0.65.

**Stability:** a gesture counts only after 5 matching frames in a row, and a short loss of tracking does not stop the rover immediately.

**Obstacle stop:** from 1.5 m the rover eases down in proportion to the distance, then brakes at about 40 cm. Only forward motion is blocked, so it can still reverse away.

## Hardware

- Laptop with a webcam
- Raspberry Pi 4 Model B
- L298N motor driver
- 4-wheel chassis with 4 DC gear motors
- HC-SR04 ultrasonic sensor, with a 1 kOhm and a 2 kOhm resistor
- 12 V battery and a buck converter (to about 5 V) for the Pi

![Wiring diagram](wiring-diagram.png)

| Signal | Pi pin | Connected to |
|---|---|---|
| Left side direction | GPIO17 (pin 11), GPIO27 (pin 13) | L298N IN1, IN2 |
| Right side direction | GPIO22 (pin 15), GPIO23 (pin 16) | L298N IN3, IN4 |
| Left / right speed (PWM) | GPIO12 (pin 32), GPIO13 (pin 33) | L298N ENA, ENB |
| Sensor power | 5 V (pin 2) | HC-SR04 VCC |
| Sensor trigger | GPIO5 (pin 29) | HC-SR04 TRIG |
| Sensor echo | GPIO6 (pin 31) | HC-SR04 ECHO through the resistor divider |
| Ground | GND (pin 9) | Common ground |

The echo output is 5 V and the Pi's pins tolerate only 3.3 V, so the echo goes through a 1 kOhm resistor to the Pi pin, with a 2 kOhm resistor from that pin to ground. Take the jumper caps off ENA and ENB on the L298N, or PWM speed control will not work. Join all grounds (battery, L298N, Pi, sensor).

## Getting started

**Laptop** (Windows, Python 3.10):

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

Set `PI_IP` in `laptop/gesture_sender.py` to your Pi's address, then run:

```
python laptop/gesture_sender.py
```

Press `q` in the camera window to quit. The camera is opened with DirectShow (`cv2.CAP_DSHOW`), which is Windows only; on Linux or macOS remove that argument.

**Raspberry Pi** (Raspberry Pi OS, Python 3, gpiozero):

```
python3 pi/pi_rover.py
```

Put both devices on the same network; a phone hotspot works well.

**Testing without the rover:** run `python laptop/fake_receiver.py`, set `PI_IP = "127.0.0.1"` in the sender, and watch the commands arrive. `laptop/speed_test.py` shows the speed bands on the camera view without any networking.

## Project structure

```
laptop/gesture_sender.py   gesture recognition and UDP sender
laptop/speed_test.py       camera view with speed bands (no network)
laptop/fake_receiver.py    prints received commands, for testing
pi/pi_rover.py             motor control, obstacle stop and watchdog
requirements.txt           laptop dependencies
```

## Notes

- The rover has no wheel feedback, so it can drift sideways. A small power trim helps at the slow and medium levels; the highest level drifts more.
- UDP has no authentication, so use a network you trust.
