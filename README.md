# CoachBuddy

AI basketball coaching system that watches you shoot and gives real-time form feedback.

## What This Is

CoachBuddy is an open-source basketball training system built by [Rishith Chennupati](https://github.com/Cyntax1). It combines three pieces: a servo-powered gimbal that physically tracks a player on court, a Python computer vision server that analyzes shooting form using MediaPipe pose detection, and an iOS app that shows scores and coaching tips after every shot.

The idea is simple. Mount a phone on the gimbal, set it up courtside, and start shooting. The gimbal keeps the camera pointed at you. The CV server watches the video feed, detects when you take a shot, measures your joint angles at key moments (set point, release, follow-through), and sends a form score plus coaching feedback to the app on your phone.

The whole hardware setup costs about $88 in parts.

## How the Pieces Fit Together

```
Phone on Gimbal (camera)
        |
        | video feed
        v
Python CV Server (your Mac/laptop)
  - MediaPipe pose detection
  - Shot detection (state machine: idle > loading > shooting > released)
  - Form scoring (elbow, release, follow-through, knee bend, balance)
  - Trajectory estimation
        |
        | WebSocket (JSON)
        v
iOS App (your iPhone)
  - Live session score
  - Per-shot breakdown with angle measurements
  - Coaching tips ("bend your knees more", "extend on follow-through")
  - Shot history
        |
        | HTTP commands
        v
Arduino Gimbal Controller
  - 2-axis pan/tilt with PID-controlled servo tracking
  - Receives target position from CV server, smoothly follows
```

The CV server is the hub. It captures video, runs pose detection, detects shot attempts, scores form, and broadcasts results over WebSocket. The iOS app connects to the server, receives shot data, and displays it. The gimbal controller receives tracking coordinates and adjusts the camera position using PID control so the movement is smooth rather than jerky.

### How Shot Detection Works

The shot detector uses a state machine that tracks the shooting wrist relative to the shoulder and hip over time:

1. **Idle to Loading**: The wrist rises above hip level
2. **Loading to Shooting**: The wrist passes shoulder level with upward velocity above a threshold
3. **Shooting to Released**: The wrist velocity drops (deceleration after peak release)
4. **Released to Idle**: If the shot lasted at least 200ms, it counts as a valid shot and gets scored

### How Form Scoring Works

Each shot gets scored on five metrics with a weighted overall score:

| Metric | What It Measures | Ideal Range | Weight |
|--------|-----------------|-------------|--------|
| Elbow angle | Arm bend at set point | 85 to 95 degrees | 25% |
| Release angle | Wrist angle relative to vertical at release | 45 to 55 degrees | 25% |
| Follow-through | Full arm extension after release | 160 to 180 degrees | 20% |
| Knee bend | Lower body engagement at shot start | 100 to 120 degrees | 15% |
| Balance | Shoulder-hip horizontal alignment | Within 5% offset | 15% |

The system generates coaching feedback based on which scores fall below 70%. For example, a low knee bend score produces "Bend your knees more, power comes from your legs."

## Hardware You Need

| Component | Purpose | Approx. Cost |
|-----------|---------|-------------|
| Arduino Uno R4 WiFi | Gimbal controller with built-in WiFi | ~$30 |
| PCA9685 16-channel PWM Driver | Controls both gimbal servos over I2C | ~$8 |
| 2x MG996R Servos | Pan and tilt axes for the gimbal | ~$20 |
| Phone mount bracket | Holds the phone on the gimbal | ~$10 |
| 6V 5A Power Supply | Powers the servos | ~$12 |
| 3D-printed gimbal frame | Structural housing for the servos and mount | ~$8 |

**Total: about $88**

You also need an iPhone (iOS 18+), a Mac with Xcode 16+, and a laptop or Mac to run the Python CV server.

## Project Structure

```
CoachBuddy/
├── firmware/
│   ├── gimbal-controller/        # Arduino gimbal with PID tracking
│   │   ├── gimbal-controller.ino
│   │   └── credentials.h.example
│   └── sensor-hub/               # IMU sensor data collection
│       └── sensor-hub.ino
├── cv/
│   ├── server.py                 # WebSocket server, camera capture, main loop
│   ├── analysis/
│   │   ├── shot_detector.py      # State machine for detecting shot attempts
│   │   ├── form_analyzer.py      # Scores form on 5 metrics with coaching tips
│   │   └── trajectory.py         # Ball trajectory estimation
│   ├── models/
│   │   └── shot_classifier.py    # ML-based shot type classification
│   └── utils/
│       ├── pose.py               # MediaPipe pose snapshot wrapper
│       ├── angles.py             # Joint angle calculation utilities
│       └── drawing.py            # Overlay drawing for the debug view
├── ios-app/
│   └── CoachBuddy/
│       ├── CoachBuddyApp.swift   # App entry point
│       ├── Views/                # DashboardView, SettingsView
│       ├── ViewModels/           # SessionViewModel (MVVM pattern)
│       ├── Models/               # ShotData, ServerMessage
│       ├── Services/             # WebSocketService
│       └── Components/           # ScoreRing and other reusable UI pieces
├── tests/
│   └── cv/                       # Tests for form analysis, shot detection, angles
└── requirements.txt              # Python dependencies
```

## Setup (macOS)

### 1. Python CV Server

You need Python 3.9+ and a webcam (or the phone camera feed from the gimbal).

```bash
# Clone the repo
git clone https://github.com/rishith-c/CoachBuddy.git
cd CoachBuddy

# Create a virtual environment (recommended)
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

The dependencies are: opencv-python, mediapipe, numpy, websockets, and scipy.

Start the server:

```bash
python -m cv.server --port 8765 --camera 0
```

The `--camera` flag selects which camera to use (0 is usually the built-in webcam). A debug window will open showing the pose overlay. Press `q` or Escape to quit.

### 2. Flash the Gimbal

1. Install [Arduino IDE](https://www.arduino.cc/en/software) for macOS
2. Install libraries through Library Manager: `WiFiS3`, `Adafruit PWM Servo Driver Library`
3. Open `firmware/gimbal-controller/gimbal-controller.ino`
4. Copy `credentials.h.example` to `credentials.h` and add your WiFi network name and password
5. Connect the Arduino via USB, select the board and port, and upload

The gimbal will center itself on startup. Once connected to WiFi, it prints its IP address to the Serial Monitor (115200 baud). You can also open that IP in a browser to get a web control page.

### 3. iOS App

1. Open `ios-app/CoachBuddy` in Xcode
2. Build and run on your iPhone (Cmd+R)
3. On the Dashboard, enter the CV server's IP and port (for example `192.168.1.50:8765`) and tap Connect

The app connects to the CV server over WebSocket. When you take a shot that the CV server detects, the app immediately shows the form score, per-metric breakdown, and coaching tips.

### Running Without the Gimbal

You can use the CV server and iOS app without the gimbal hardware. Just point a webcam at yourself shooting, start the server, and connect the app. The gimbal only adds automatic camera tracking. The shot analysis works with any camera feed.

## Demo

<!-- Add photo: gimbal hardware assembled with phone mounted, courtside -->
<!-- Add photo: CV server debug window showing pose skeleton overlay during a shot -->
<!-- Add photo: iOS app dashboard showing session score, shot breakdown, and coaching tips -->
<!-- Add video: short clip of the full system in action, from shot to feedback -->

## Running Tests

```bash
python -m pytest tests/ -v
```

The test suite covers the angle calculations, shot detection state machine, and form scoring logic.

## License

MIT License. See [LICENSE](LICENSE).

## Acknowledgments

Built with MediaPipe, OpenCV, Arduino, and SwiftUI. Inspired by wanting to make basketball coaching accessible to anyone with a phone and a hoop.
