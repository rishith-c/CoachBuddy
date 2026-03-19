/*
 * CoachBuddy Sensor Hub
 *
 * Optional IMU module that mounts on the player's shooting arm
 * to capture acceleration and gyroscope data during shots.
 * Streams data over BLE to the iOS app for enhanced form analysis.
 *
 * Hardware:
 *   - Arduino Nano 33 BLE (or compatible)
 *   - Built-in LSM9DS1 IMU (accel + gyro + magnetometer)
 *
 * This is an optional expansion module — the core system works
 * with camera-only tracking via the gimbal + CV server.
 */

#include <Arduino_LSM9DS1.h>

// Sampling rate
const unsigned long SAMPLE_INTERVAL_MS = 10; // 100Hz
unsigned long lastSample = 0;

// Shot detection state
float accelMagnitude = 0;
float peakAccel = 0;
bool shotInProgress = false;
unsigned long shotStartTime = 0;

// Calibration offsets
float accelOffsetX = 0, accelOffsetY = 0, accelOffsetZ = 0;
float gyroOffsetX = 0, gyroOffsetY = 0, gyroOffsetZ = 0;
bool calibrated = false;

void calibrate() {
  Serial.println("Calibrating... hold still for 2 seconds");
  delay(500);

  float ax = 0, ay = 0, az = 0;
  float gx = 0, gy = 0, gz = 0;
  int count = 0;

  unsigned long start = millis();
  while (millis() - start < 2000) {
    float tax, tay, taz, tgx, tgy, tgz;
    if (IMU.accelerationAvailable() && IMU.gyroscopeAvailable()) {
      IMU.readAcceleration(tax, tay, taz);
      IMU.readGyroscope(tgx, tgy, tgz);
      ax += tax; ay += tay; az += taz;
      gx += tgx; gy += tgy; gz += tgz;
      count++;
    }
    delay(10);
  }

  if (count > 0) {
    accelOffsetX = ax / count;
    accelOffsetY = ay / count;
    accelOffsetZ = (az / count) - 1.0; // Remove gravity
    gyroOffsetX = gx / count;
    gyroOffsetY = gy / count;
    gyroOffsetZ = gz / count;
    calibrated = true;
    Serial.println("Calibration complete");
  }
}

void setup() {
  Serial.begin(115200);
  delay(1000);

  if (!IMU.begin()) {
    Serial.println("IMU initialization failed");
    while (true);
  }

  Serial.println("CoachBuddy Sensor Hub");
  Serial.print("Accelerometer rate: ");
  Serial.print(IMU.accelerationSampleRate());
  Serial.println(" Hz");
  Serial.print("Gyroscope rate: ");
  Serial.print(IMU.gyroscopeSampleRate());
  Serial.println(" Hz");

  calibrate();
}

void loop() {
  unsigned long now = millis();
  if (now - lastSample < SAMPLE_INTERVAL_MS) return;
  lastSample = now;

  float ax, ay, az, gx, gy, gz;

  if (!IMU.accelerationAvailable() || !IMU.gyroscopeAvailable()) return;

  IMU.readAcceleration(ax, ay, az);
  IMU.readGyroscope(gx, gy, gz);

  // Apply calibration offsets
  if (calibrated) {
    ax -= accelOffsetX;
    ay -= accelOffsetY;
    az -= accelOffsetZ;
    gx -= gyroOffsetX;
    gy -= gyroOffsetY;
    gz -= gyroOffsetZ;
  }

  // Calculate acceleration magnitude
  accelMagnitude = sqrt(ax * ax + ay * ay + az * az);

  // Shot detection: high upward acceleration
  if (!shotInProgress && accelMagnitude > 2.5) {
    shotInProgress = true;
    shotStartTime = now;
    peakAccel = accelMagnitude;
    Serial.println("SHOT_START");
  }

  if (shotInProgress) {
    if (accelMagnitude > peakAccel) {
      peakAccel = accelMagnitude;
    }

    // Shot ends when acceleration drops
    if (accelMagnitude < 1.2 && (now - shotStartTime) > 200) {
      shotInProgress = false;
      unsigned long duration = now - shotStartTime;

      // Output shot data as JSON for the iOS app
      Serial.print("{\"type\":\"imu_shot\",\"peak_g\":");
      Serial.print(peakAccel, 2);
      Serial.print(",\"duration_ms\":");
      Serial.print(duration);
      Serial.print(",\"gyro_peak\":[");
      Serial.print(gx, 1);
      Serial.print(",");
      Serial.print(gy, 1);
      Serial.print(",");
      Serial.print(gz, 1);
      Serial.println("]}");

      peakAccel = 0;
    }

    // Timeout safety
    if (now - shotStartTime > 3000) {
      shotInProgress = false;
      peakAccel = 0;
    }
  }

  // Stream continuous data (can be toggled by command)
  if (Serial.available()) {
    char cmd = Serial.read();
    if (cmd == 'c') calibrate();
  }
}
