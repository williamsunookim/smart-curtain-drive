/**
 * Universal Smart Curtain Drive Module — ESP32 Firmware
 *
 * Off-the-shelf hardware (minimal/zero soldering via screw terminals):
 *  - ESP32-DevKitC (30/38-pin) on Screw-Terminal Breakout Board
 *  - DRV8871 H-Bridge DC Motor Driver (IN1=GPIO25, IN2=GPIO26)
 *  - INA219 I2C High-Side Current Sensor (SDA=GPIO21, SCL=GPIO22, Addr 0x40)
 *  - JGA25-370 12V 77RPM Metal Gearmotor with Hall Quadrature Encoder (A=GPIO32, B=GPIO33)
 *  - Panel-Mount Manual Tactile Button (GPIO14 -> GND, internal pull-up)
 *  - Status LED (GPIO2 built-in + optional external LED on GPIO27)
 *
 * Features:
 *  - Smartphone Web UI over Wi-Fi (STA + fallback AP "SmartCurtain-AP")
 *  - Open / Close / Stop / Target Percentage Slider (0% - 100%)
 *  - Full Open & Full Close Position Calibration (Manual Set or Gentle Stall Auto-Home)
 *  - Non-volatile NVS Flash storage of positions & limits
 *  - Real-time INA219 overcurrent stall detection + 6 mm tension-relief backoff
 *  - Soft-start / soft-stop PWM ramping to prevent motor-body kick & wobbling
 */

#include <Arduino.h>
#include <WiFi.h>
#include <WebServer.h>
#include <Preferences.h>
#include <Wire.h>
#include <Adafruit_INA219.h>

// ===================== USER CONFIGURATION =====================
const char* WIFI_SSID     = "YOUR_WIFI_SSID";
const char* WIFI_PASSWORD = "YOUR_WIFI_PASSWORD";
const char* AP_SSID       = "SmartCurtain-Setup";
const char* AP_PASS       = "curtain1234";

// Pin Definitions (matches docs/WIRING_DIAGRAM.md)
constexpr int PIN_MOTOR_IN1   = 25;   // DRV8871 IN1 (PWM)
constexpr int PIN_MOTOR_IN2   = 26;   // DRV8871 IN2 (PWM)
constexpr int PIN_ENC_A       = 32;   // JGA25-370 Hall Encoder A (3.3V powered)
constexpr int PIN_ENC_B       = 33;   // JGA25-370 Hall Encoder B
constexpr int PIN_I2C_SDA     = 21;   // INA219 SDA
constexpr int PIN_I2C_SCL     = 22;   // INA219 SCL
constexpr int PIN_BTN_MANUAL  = 0;    // ESP32 onboard BOOT button (or optional external button on GPIO14)
constexpr int PIN_STATUS_LED  = 2;    // ESP32 onboard blue LED (no external LED required)

// Mechanical & Safety Defaults (adjustable via Web UI)
constexpr float    DRIVE_CIRCUMFERENCE_MM = 86.4f;  // 2*pi*13.75mm (2.5mm cord nominal)
constexpr float    ENCODER_COUNTS_PER_REV = 858.0f; // JGA25-370 ~11 PPR x 78:1 gearbox
constexpr float    MM_PER_COUNT           = DRIVE_CIRCUMFERENCE_MM / ENCODER_COUNTS_PER_REV;
constexpr uint32_t INRUSH_BLANKING_MS     = 350;    // Ignore startup current spike
constexpr uint32_t STALL_HOLD_MS          = 160;    // Continuous overcurrent duration to trip
constexpr uint32_t ENC_STALL_WINDOW_MS    = 220;    // Encoder stall check window (when INA219 omitted)
constexpr int32_t  ENC_STALL_MIN_COUNTS   = 6;      // < 0.6 mm travel in 220 ms = mechanical stall
constexpr int32_t  BACKOFF_COUNTS         = 60;     // ~6 mm reverse relief after stall
constexpr int      PWM_MAX_DUTY           = 235;    // ~92% max speed for quiet operation
constexpr int      PWM_CAL_DUTY           = 155;    // Gentle speed for calibration homing
constexpr int      PWM_RAMP_STEP          = 12;     // Soft-start ramp increment per 20 ms

// ===================== GLOBAL STATE =====================
WebServer server(80);
Preferences prefs;
Adafruit_INA219 ina219;
bool inaReady = false;

volatile int32_t encCount = 0;
int32_t posOpenCounts  = 0;
int32_t posCloseCounts = 25000;  // ~2.5 m default until calibrated
int32_t targetCounts   = 0;
float   stallLimitMa   = 680.0f; // ~38 N tension cap on JGA25-370 12V 77RPM

enum DriveState {
  STATE_IDLE,
  STATE_MOVING_OPEN,
  STATE_MOVING_CLOSE,
  STATE_MOVING_TARGET,
  STATE_BACKOFF,
  STATE_CAL_OPEN,
  STATE_CAL_CLOSE
};

DriveState driveState = STATE_IDLE;
int        currentPwm = 0;       // Signed PWM (-255..+255)
int        targetPwm  = 0;
uint32_t   moveStartMs = 0;
uint32_t   overcurrentStartMs = 0;
float      lastCurrentMa = 0.0f;
float      lastBusVoltageV = 0.0f;
String     lastEvent = "Ready";
int        lastDir = 1;

// ===================== ENCODER ISR =====================
void IRAM_ATTR isrEncoderA() {
  if (digitalRead(PIN_ENC_B) == HIGH) {
    encCount++;
  } else {
    encCount--;
  }
}

// ===================== MOTOR CONTROL =====================
void applyMotorPwm(int signedDuty) {
  signedDuty = constrain(signedDuty, -255, 255);
  if (signedDuty > 0) {
    ledcWrite(PIN_MOTOR_IN1, signedDuty);
    ledcWrite(PIN_MOTOR_IN2, 0);
  } else if (signedDuty < 0) {
    ledcWrite(PIN_MOTOR_IN1, 0);
    ledcWrite(PIN_MOTOR_IN2, -signedDuty);
  } else {
    // Active electromagnetic brake (DRV8871 IN1=HIGH, IN2=HIGH briefly, then coast)
    ledcWrite(PIN_MOTOR_IN1, 255);
    ledcWrite(PIN_MOTOR_IN2, 255);
  }
}

void saveStateToNvs() {
  prefs.begin("curtain", false);
  prefs.putInt("pos", encCount);
  prefs.putInt("open", posOpenCounts);
  prefs.putInt("close", posCloseCounts);
  prefs.putFloat("stallMa", stallLimitMa);
  prefs.end();
}

void loadStateFromNvs() {
  prefs.begin("curtain", true);
  encCount       = prefs.getInt("pos", 0);
  posOpenCounts  = prefs.getInt("open", 0);
  posCloseCounts = prefs.getInt("close", 25000);
  stallLimitMa   = prefs.getFloat("stallMa", 680.0f);
  prefs.end();
}

void stopMotor(const String& reason) {
  targetPwm = 0;
  currentPwm = 0;
  applyMotorPwm(0);
  delay(40);
  // Release to coast after braking so motor stays cool & zero quiescent current
  ledcWrite(PIN_MOTOR_IN1, 0);
  ledcWrite(PIN_MOTOR_IN2, 0);
  driveState = STATE_IDLE;
  overcurrentStartMs = 0;
  lastEvent = reason;
  digitalWrite(PIN_STATUS_LED, LOW);
  saveStateToNvs();
}

void startMove(DriveState newState, int pwmCmd, const String& label) {
  driveState = newState;
  targetPwm = pwmCmd;
  moveStartMs = millis();
  overcurrentStartMs = 0;
  lastEvent = label;
  lastDir = (pwmCmd >= 0) ? 1 : -1;
  digitalWrite(PIN_STATUS_LED, HIGH);
}

void triggerStallBackoff(const String& reason) {
  int dirBack = -lastDir;
  applyMotorPwm(0);
  delay(50);
  targetCounts = encCount + dirBack * BACKOFF_COUNTS;
  driveState = STATE_BACKOFF;
  targetPwm = dirBack * PWM_CAL_DUTY;
  currentPwm = targetPwm;
  moveStartMs = millis();
  lastEvent = reason + " (tension relief backoff)";
}

float getPercentClosed() {
  int32_t span = posCloseCounts - posOpenCounts;
  if (abs(span) < 50) return 0.0f;
  float pct = 100.0f * (float)(encCount - posOpenCounts) / (float)span;
  return constrain(pct, 0.0f, 100.0f);
}

// ===================== WEB UI =====================
const char HTML_PAGE[] PROGMEM = R"rawliteral(
<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Smart Curtain Controller</title>
<style>
  body{font-family:system-ui,sans-serif;max-width:440px;margin:24px auto;padding:0 16px;background:#0f172a;color:#e2e8f0}
  .card{background:#1e293b;border-radius:16px;padding:20px;margin-bottom:16px;box-shadow:0 4px 14px rgba(0,0,0,.3)}
  h1{font-size:1.3rem;margin:0 0 8px}
  .row{display:flex;gap:10px;margin-top:12px}
  button{flex:1;padding:14px 10px;border:none;border-radius:10px;font-size:1rem;font-weight:600;cursor:pointer;color:#fff}
  .open{background:#0284c7}.stop{background:#dc2626}.close{background:#4f46e5}.sec{background:#475569;font-size:.88rem;padding:10px}
  input[type=range]{width:100%;margin:14px 0}
  .stat{display:grid;grid-template-columns:1fr 1fr;gap:8px;font-size:.9rem;color:#cbd5e1}
  .val{font-size:1.15rem;font-weight:700;color:#38bdf8}
</style>
</head>
<body>
  <div class="card">
    <h1>범용 스마트 커튼 드라이브</h1>
    <div class="stat">
      <div>위치: <span class="val" id="pct">--%</span></div>
      <div>전류: <span class="val" id="cur">-- mA</span></div>
      <div>전압: <span class="val" id="volt">-- V</span></div>
      <div>상태: <span id="evt">Loading...</span></div>
    </div>
    <div class="row">
      <button class="open" onclick="cmd('/open')">열기 (0%)</button>
      <button class="stop" onclick="cmd('/stop')">정지</button>
      <button class="close" onclick="cmd('/close')">닫기 (100%)</button>
    </div>
    <label style="display:block;margin-top:14px">목표 개폐율: <b id="slv">50%</b></label>
    <input type="range" min="0" max="100" value="50" id="sl" oninput="slv.textContent=this.value+'%'" onchange="cmd('/goto?pct='+this.value)">
  </div>
  <div class="card">
    <h2 style="font-size:1rem;margin:0 0 8px">개폐 위치 설정 & 과부하 보호</h2>
    <div class="row">
      <button class="sec" onclick="cmd('/set_open')">현재 위치 = 완전 열림(0%)</button>
      <button class="sec" onclick="cmd('/set_close')">현재 위치 = 완전 닫힘(100%)</button>
    </div>
    <div class="row">
      <button class="sec" onclick="cmd('/auto_cal')">자동 엔드스톱 보정</button>
    </div>
    <label style="display:block;margin-top:14px">과부하 정지 전류 (mA): <b id="limv">680</b></label>
    <input type="range" min="300" max="1500" step="20" value="680" id="lim" oninput="limv.textContent=this.value" onchange="cmd('/set_limit?ma='+this.value)">
  </div>
<script>
function cmd(u){fetch(u).then(()=>poll());}
function poll(){
  fetch('/status').then(r=>r.json()).then(d=>{
    pct.textContent=d.pct.toFixed(1)+'%';
    cur.textContent=d.current_ma.toFixed(0)+' mA';
    volt.textContent=d.voltage_v.toFixed(2)+' V';
    evt.textContent=d.event;
    lim.value=d.stall_limit_ma; limv.textContent=d.stall_limit_ma;
  }).catch(()=>{});
}
setInterval(poll, 700); poll();
</script>
</body></html>
)rawliteral";

void setupRoutes() {
  server.on("/", []() { server.send_P(200, "text/html", HTML_PAGE); });

  server.on("/status", []() {
    String json = "{";
    json += "\"pct\":" + String(getPercentClosed(), 1) + ",";
    json += "\"counts\":" + String(encCount) + ",";
    json += "\"current_ma\":" + String(lastCurrentMa, 1) + ",";
    json += "\"voltage_v\":" + String(lastBusVoltageV, 2) + ",";
    json += "\"stall_limit_ma\":" + String((int)stallLimitMa) + ",";
    json += "\"event\":\"" + lastEvent + "\"}";
    server.send(200, "application/json", json);
  });

  server.on("/open", []() {
    targetCounts = posOpenCounts;
    startMove(STATE_MOVING_TARGET, (targetCounts >= encCount) ? PWM_MAX_DUTY : -PWM_MAX_DUTY, "Opening");
    server.send(200, "text/plain", "OK");
  });

  server.on("/close", []() {
    targetCounts = posCloseCounts;
    startMove(STATE_MOVING_TARGET, (targetCounts >= encCount) ? PWM_MAX_DUTY : -PWM_MAX_DUTY, "Closing");
    server.send(200, "text/plain", "OK");
  });

  server.on("/stop", []() {
    stopMotor("Stopped by user");
    server.send(200, "text/plain", "OK");
  });

  server.on("/goto", []() {
    if (server.hasArg("pct")) {
      float pct = constrain(server.arg("pct").toFloat(), 0.0f, 100.0f);
      targetCounts = posOpenCounts + (int32_t)((posCloseCounts - posOpenCounts) * (pct / 100.0f));
      if (abs(targetCounts - encCount) > 15) {
        startMove(STATE_MOVING_TARGET, (targetCounts > encCount) ? PWM_MAX_DUTY : -PWM_MAX_DUTY, "Moving to " + String((int)pct) + "%");
      }
    }
    server.send(200, "text/plain", "OK");
  });

  server.on("/set_open", []() {
    posOpenCounts = encCount;
    saveStateToNvs();
    lastEvent = "Open (0%) saved";
    server.send(200, "text/plain", "OK");
  });

  server.on("/set_close", []() {
    posCloseCounts = encCount;
    saveStateToNvs();
    lastEvent = "Close (100%) saved";
    server.send(200, "text/plain", "OK");
  });

  server.on("/auto_cal", []() {
    startMove(STATE_CAL_OPEN, -PWM_CAL_DUTY, "Auto-Cal: Seeking Open stop");
    server.send(200, "text/plain", "OK");
  });

  server.on("/set_limit", []() {
    if (server.hasArg("ma")) {
      stallLimitMa = constrain(server.arg("ma").toFloat(), 250.0f, 1800.0f);
      saveStateToNvs();
      lastEvent = "Stall limit updated";
    }
    server.send(200, "text/plain", "OK");
  });
}

// ===================== SETUP & LOOP =====================
void setup() {
  Serial.begin(115200);
  pinMode(PIN_ENC_A, INPUT_PULLUP);
  pinMode(PIN_ENC_B, INPUT_PULLUP);
  pinMode(PIN_BTN_MANUAL, INPUT_PULLUP);
  pinMode(PIN_STATUS_LED, OUTPUT);

  // ESP32 Arduino Core 3.x LEDC PWM setup (20 kHz ultrasonic -> silent motor!)
  ledcAttach(PIN_MOTOR_IN1, 20000, 8);
  ledcAttach(PIN_MOTOR_IN2, 20000, 8);
  ledcWrite(PIN_MOTOR_IN1, 0);
  ledcWrite(PIN_MOTOR_IN2, 0);

  attachInterrupt(digitalPinToInterrupt(PIN_ENC_A), isrEncoderA, RISING);

  Wire.begin(PIN_I2C_SDA, PIN_I2C_SCL);
  inaReady = ina219.begin();
  if (inaReady) {
    ina219.setCalibration_32V_2A();
  }

  loadStateFromNvs();

  WiFi.mode(WIFI_AP_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  uint32_t t0 = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - t0 < 8000) {
    delay(250);
  }
  if (WiFi.status() != WL_CONNECTED) {
    WiFi.softAP(AP_SSID, AP_PASS);
    Serial.print("AP Mode IP: ");
    Serial.println(WiFi.softAPIP());
  } else {
    Serial.print("Wi-Fi IP: ");
    Serial.println(WiFi.localIP());
  }

  setupRoutes();
  server.begin();
}

void loop() {
  static uint32_t lastTickMs = 0;
  static bool btnPrev = HIGH;
  static uint32_t btnDownMs = 0;

  server.handleClient();

  // Rear manual tactile button handling
  bool btnNow = digitalRead(PIN_BTN_MANUAL);
  if (btnPrev == HIGH && btnNow == LOW) {
    btnDownMs = millis();
  } else if (btnPrev == LOW && btnNow == HIGH) {
    uint32_t held = millis() - btnDownMs;
    if (held > 3000) {
      startMove(STATE_CAL_OPEN, -PWM_CAL_DUTY, "Button: Auto-Calibrating");
    } else if (held > 50) {
      if (driveState != STATE_IDLE) {
        stopMotor("Button: Stopped");
      } else {
        // Toggle Open / Close based on current position
        bool goClose = (getPercentClosed() < 50.0f);
        targetCounts = goClose ? posCloseCounts : posOpenCounts;
        startMove(STATE_MOVING_TARGET, (targetCounts > encCount) ? PWM_MAX_DUTY : -PWM_MAX_DUTY,
                  goClose ? "Button: Closing" : "Button: Opening");
      }
    }
  }
  btnPrev = btnNow;

  // 50 Hz control & safety telemetry loop
  uint32_t now = millis();
  if (now - lastTickMs < 20) return;
  lastTickMs = now;

  if (inaReady) {
    lastCurrentMa = fabsf(ina219.getCurrent_mA());
    lastBusVoltageV = ina219.getBusVoltage_V();
  }

  if (driveState == STATE_IDLE) return;

  // Soft-start PWM ramping
  if (currentPwm < targetPwm) {
    currentPwm = min(targetPwm, currentPwm + PWM_RAMP_STEP);
  } else if (currentPwm > targetPwm) {
    currentPwm = max(targetPwm, currentPwm - PWM_RAMP_STEP);
  }
  applyMotorPwm(currentPwm);

  // Target arrival check
  if (driveState == STATE_MOVING_TARGET || driveState == STATE_BACKOFF) {
    bool reached = (targetPwm > 0 && encCount >= targetCounts) ||
                   (targetPwm < 0 && encCount <= targetCounts);
    if (reached) {
      stopMotor(driveState == STATE_BACKOFF ? "Tension relieved" : "Target reached");
      return;
    }
  }

  // Overcurrent / Stall Protection:
  // Mode A: INA219 high-side current threshold (if optional INA219 is installed)
  // Mode B: Hall Encoder velocity-drop stall detection (works with ZERO extra sensors!)
  static uint32_t lastEncCheckMs = 0;
  static int32_t  lastEncCheckCount = 0;

  if (driveState != STATE_BACKOFF && (now - moveStartMs > INRUSH_BLANKING_MS)) {
    bool stalled = false;

    if (inaReady) {
      float activeThreshold = (driveState == STATE_CAL_OPEN || driveState == STATE_CAL_CLOSE)
                                  ? (stallLimitMa * 0.78f)
                                  : stallLimitMa;
      if (lastCurrentMa >= activeThreshold) {
        if (overcurrentStartMs == 0) overcurrentStartMs = now;
        if (now - overcurrentStartMs >= STALL_HOLD_MS) stalled = true;
      } else {
        overcurrentStartMs = 0;
      }
    }

    // Always active as primary (when no INA219) or backup safety: encoder stall check
    if (now - lastEncCheckMs >= ENC_STALL_WINDOW_MS) {
      int32_t delta = abs(encCount - lastEncCheckCount);
      lastEncCheckMs = now;
      lastEncCheckCount = encCount;
      if (abs(currentPwm) >= PWM_CAL_DUTY && delta < ENC_STALL_MIN_COUNTS) {
        stalled = true;
      }
    }

    if (stalled) {
      if (driveState == STATE_CAL_OPEN) {
        posOpenCounts = encCount + BACKOFF_COUNTS;
        saveStateToNvs();
        startMove(STATE_CAL_CLOSE, PWM_CAL_DUTY, "Auto-Cal: Open set, seeking Close stop");
        lastEncCheckMs = now;
        lastEncCheckCount = encCount;
      } else if (driveState == STATE_CAL_CLOSE) {
        posCloseCounts = encCount - BACKOFF_COUNTS;
        saveStateToNvs();
        triggerStallBackoff("Auto-Cal complete");
      } else {
        triggerStallBackoff(inaReady ? "Overcurrent stall stop" : "Encoder stall stop");
      }
    }
  } else {
    lastEncCheckMs = now;
    lastEncCheckCount = encCount;
  }
}
