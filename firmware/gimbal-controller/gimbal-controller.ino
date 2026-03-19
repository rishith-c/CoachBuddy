/*
 * CoachBuddy Gimbal Controller
 *
 * 2-axis servo gimbal that tracks a player's position using commands
 * from the CV server. Uses PID control for smooth tracking.
 *
 * Hardware:
 *   - Arduino Uno R4 WiFi (Freenove Rev4 V5 compatible)
 *   - PCA9685 16-channel PWM servo driver
 *   - MG996R servo x2 (pan + tilt)
 *   - 6V 5A power supply
 */

#include <WiFiS3.h>
#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>

// WiFi credentials — create credentials.h from the example file
#include "credentials.h"

const char* ssid = WIFI_SSID;
const char* password = WIFI_PASS;
WiFiServer server(80);

// PCA9685
Adafruit_PWMServoDriver pwm = Adafruit_PWMServoDriver(0x40);

// Servo channels
#define PAN_CHANNEL  0
#define TILT_CHANNEL 1

// Servo pulse limits (MG996R)
#define SERVO_MIN 150
#define SERVO_MAX 600
#define SERVO_MID 375

// PID constants for smooth tracking
#define KP 0.08
#define KI 0.001
#define KD 0.02

// Current positions (PWM pulse values)
float panPos = SERVO_MID;
float tiltPos = SERVO_MID;

// PID state
float panError = 0, panLastError = 0, panIntegral = 0;
float tiltError = 0, tiltLastError = 0, tiltIntegral = 0;

// Target position from CV server (normalized 0.0 - 1.0)
float targetX = 0.5;
float targetY = 0.5;

// Status
String status = "IDLE";
bool trackingEnabled = false;

// Rate limiting
unsigned long lastUpdate = 0;
const unsigned long UPDATE_INTERVAL_MS = 20; // 50Hz

/* ========== HTML CONTROL PAGE ========== */
const char webpage[] PROGMEM = R"rawliteral(
<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body { font-family: Arial; text-align:center; background:#1a1a2e; color:#eee; padding:20px; }
h1 { color:#e94560; }
.btn { font-size:18px; padding:15px 30px; margin:10px; border:none; border-radius:8px; cursor:pointer; }
.track { background:#0f3460; color:white; }
.stop { background:#e94560; color:white; }
.center { background:#16213e; color:white; }
.status { font-size:20px; margin:20px; padding:15px; background:#16213e; border-radius:8px; }
</style>
</head>
<body>
<h1>CoachBuddy Gimbal</h1>
<div class="status">Status: <span id="s">IDLE</span></div>
<button class="btn track" onclick="fetch('/track')">START TRACKING</button>
<button class="btn stop" onclick="fetch('/stop')">STOP</button>
<button class="btn center" onclick="fetch('/center')">CENTER</button>
<script>
setInterval(() => {
  fetch('/status').then(r=>r.text()).then(t=>document.getElementById('s').innerText=t);
}, 500);
</script>
</body>
</html>
)rawliteral";

/* ========== PID CONTROL ========== */
float pidCompute(float target, float current, float *error, float *lastErr, float *integral) {
  *error = target - current;
  *integral += *error;

  // Clamp integral to prevent windup
  if (*integral > 1000) *integral = 1000;
  if (*integral < -1000) *integral = -1000;

  float derivative = *error - *lastErr;
  *lastErr = *error;

  return (KP * (*error)) + (KI * (*integral)) + (KD * derivative);
}

/* ========== SERVO CONTROL ========== */
void setServo(uint8_t channel, float pulseValue) {
  int pulse = constrain((int)pulseValue, SERVO_MIN, SERVO_MAX);
  pwm.setPWM(channel, 0, pulse);
}

void centerGimbal() {
  panPos = SERVO_MID;
  tiltPos = SERVO_MID;
  setServo(PAN_CHANNEL, panPos);
  setServo(TILT_CHANNEL, tiltPos);
  panIntegral = 0;
  tiltIntegral = 0;
}

void updateTracking() {
  if (!trackingEnabled) return;

  unsigned long now = millis();
  if (now - lastUpdate < UPDATE_INTERVAL_MS) return;
  lastUpdate = now;

  // Map normalized target (0-1) to servo range
  float panTarget = SERVO_MIN + (targetX * (SERVO_MAX - SERVO_MIN));
  float tiltTarget = SERVO_MIN + (targetY * (SERVO_MAX - SERVO_MIN));

  // PID for smooth movement
  float panAdjust = pidCompute(panTarget, panPos, &panError, &panLastError, &panIntegral);
  float tiltAdjust = pidCompute(tiltTarget, tiltPos, &tiltError, &tiltLastError, &tiltIntegral);

  panPos += panAdjust;
  tiltPos += tiltAdjust;

  panPos = constrain(panPos, SERVO_MIN, SERVO_MAX);
  tiltPos = constrain(tiltPos, SERVO_MIN, SERVO_MAX);

  setServo(PAN_CHANNEL, panPos);
  setServo(TILT_CHANNEL, tiltPos);
}

/* ========== SETUP ========== */
void setup() {
  Serial.begin(115200);
  delay(1000);

  Wire.begin();
  pwm.begin();
  pwm.setPWMFreq(50);

  centerGimbal();

  Serial.println("Connecting to WiFi...");
  WiFi.begin(ssid, password);

  unsigned long start = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - start < 20000) {
    delay(300);
    Serial.print(".");
  }

  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("\nWiFi failed. Running in standalone mode.");
    status = "NO WIFI";
  } else {
    server.begin();
    Serial.print("\nIP: ");
    Serial.println(WiFi.localIP());
    status = "READY";
  }
}

/* ========== HTTP HANDLER ========== */
void handleClient(WiFiClient client) {
  String req = client.readStringUntil('\n');

  if (req.indexOf("GET / ") >= 0) {
    client.println("HTTP/1.1 200 OK\nContent-Type: text/html\n");
    client.println(webpage);
  }
  else if (req.indexOf("GET /status") >= 0) {
    client.println("HTTP/1.1 200 OK\nContent-Type: text/plain\n");
    client.println(status);
  }
  else if (req.indexOf("GET /track") >= 0) {
    trackingEnabled = true;
    status = "TRACKING";
    client.println("HTTP/1.1 200 OK\n\nOK");
  }
  else if (req.indexOf("GET /stop") >= 0) {
    trackingEnabled = false;
    status = "STOPPED";
    client.println("HTTP/1.1 200 OK\n\nOK");
  }
  else if (req.indexOf("GET /center") >= 0) {
    centerGimbal();
    status = "CENTERED";
    client.println("HTTP/1.1 200 OK\n\nOK");
  }
  else if (req.indexOf("GET /target?") >= 0) {
    // Parse target position: /target?x=0.5&y=0.3
    int xIdx = req.indexOf("x=");
    int yIdx = req.indexOf("y=");
    if (xIdx >= 0 && yIdx >= 0) {
      targetX = req.substring(xIdx + 2, req.indexOf("&", xIdx)).toFloat();
      targetY = req.substring(yIdx + 2, req.indexOf(" ", yIdx)).toFloat();
      targetX = constrain(targetX, 0.0, 1.0);
      targetY = constrain(targetY, 0.0, 1.0);
    }
    client.println("HTTP/1.1 200 OK\n\nOK");
  }

  client.stop();
}

/* ========== LOOP ========== */
void loop() {
  WiFiClient client = server.available();
  if (client) handleClient(client);

  updateTracking();
}
