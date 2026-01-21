# Gesture Pong Pro

A real-time **gesture-controlled Pong game** built using **Python**, **OpenCV**, and **MediaPipe**.
The player paddle is controlled via **right-hand palm tracking**, with smooth motion mapping and gesture-based game control.

---

## Features

* Real-time **hand tracking** using MediaPipe
* Smooth paddle movement using **EMA filtering**
* Gesture-based controls:

  * ✌️ **Two fingers** → Start / Restart game
  * ✊ **Fist** → Pause game
* AI opponent with adaptive movement
* Scoreboard (first to **7 wins**)
* Automatic ball reset after each point
* Split-screen view:

  * Game window
  * Live camera feed with hand skeleton overlay

---

## Tech Stack

* **Python 3.10+**
* **OpenCV**
* **MediaPipe**
* NumPy
* Standard Python libraries

---

## Virtual Environment Setup (Recommended)

### 1. Create Virtual Environment

```bash
python -m venv venv
```

### 2. Activate Virtual Environment

**Windows**

```bash
venv\Scripts\activate
```

**macOS / Linux**

```bash
source venv/bin/activate
```

You should now see `(venv)` in your terminal.

---

## Install Dependencies

### 1. Create `requirements.txt`

```txt
opencv-python
mediapipe
numpy
```

### 2. Install All Required Packages

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

---

## Camera Access Note

* Ensure **webcam permissions** are enabled for Python
* Close other applications using the camera
* Default camera index used: `0`

---

## Run the Game

From the project root directory:

```bash
python main.py
```

---

## Controls & Gestures

| Gesture        | Action               |
| -------------- | -------------------- |
| ✌️ Two Fingers | Start / Restart game |
| ✊ Fist         | Pause game           |
| Palm Up / Down | Paddle movement      |
| `Q` key        | Quit game            |

---

## Gameplay Rules

* First player to reach **7 points** wins
* Ball speed and bounce angle depend on paddle hit position
* AI paddle tracks ball with capped speed for fairness

---

## Performance Tips

* Use a **well-lit environment**
* Keep your **right hand fully visible**
* Maintain camera at chest or shoulder height
* Avoid cluttered backgrounds

---

## Troubleshooting

### Ball not moving?

* Ensure game is **unpaused** (✌️ gesture)
* Check camera is detecting **right hand**

### Paddle not responding?

* Keep palm inside camera frame
* Avoid rapid lighting changes

### Camera window lagging?

* Reduce background applications
* Lower camera resolution in `Config`

---

## Future Improvements (Optional)

* Left-hand support
* Sound effects
* Difficulty levels
* Multiplayer mode
* Gesture calibration screen

---

## License

This project is open-source and free to use for learning and experimentation.

---

## Author

Developed by **Dhruv Sanghavi**
Gesture-based computer vision game using Python & OpenCV.


