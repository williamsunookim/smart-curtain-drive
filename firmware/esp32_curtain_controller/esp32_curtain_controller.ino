/**
 * Universal Smart Curtain Drive Module (v2.0) — ESP32 Firmware for DRV8876 + CHR-GM25-370-ABHL (4:1 Geared)
 *
 * Hardware Architecture (Zero INA219 needed — uses DRV8876 built-in IPROPI current sense!):
 *  - ESP32-DevKitC (with soldered header pins)
 *  - DRV8876 Carrier (PH/EN mode):
 *      EN     = GPIO 25 (20 kHz ultrasonic PWM speed control)
 *      PH     = GPIO 26 (Direction: HIGH=Close, LOW=Open)
 *      nSLEEP = GPIO 13 (HIGH=Active, LOW=<1 uA sleep when idle)
 *      nFAULT = GPIO 14 (Input pull-up, active LOW hardware fault)
 *      IPROPI = GPIO 34 (ADC1_CH6 analog current feedback -> real-time mA & stall auto-stop!)
 *  - CHR-GM25-370-ABHL 12V 350RPM + 4:1 Printed Spur Gear Stage (~937 counts/roller rev):
 *      Hall A = GPIO 32 (3.3V powered!)
 *      Hall B = GPIO 33
 *  - Onboard BOOT Button = GPIO 0 | Onboard Status LED = GPIO 2
 *  - Power: Always-on 12V 2-pin Screw Terminal Block -> DRV8876 VM + Mini-360 5V Buck -> ESP32 5V
 */

#include <Arduino.h>
#include <WiFi.h>
#include <WebServer.h>
#include <Preferences.h>

// ===================== USER CONFIGURATION =====================
const char* WIFI_SSID     = "YOUR_WIFI_SSID";
const char* WIFI_PASSWORD = "YOUR_WIFI_PASSWORD";
const char* AP_SSID       = "SmartCurtain-Setup";
const char* AP_PASS       = "curtain1234";

// Pin Definitions (matches docs/WIRING_DIAGRAM.md v2.0)
constexpr int PIN_DRV_EN      = 25;   // DRV8876 EN (20 kHz PWM)
constexpr int PIN_DRV_PH      = 26;   // DRV8876 PH (Direction)
constexpr int PIN_DRV_NSLEEP  = 13;   // DRV8876 nSLEEP (HIGH = awake)
constexpr int PIN_DRV_NFAULT  = 14;   // DRV8876 nFAULT (LOW = fault)
constexpr int PIN_DRV_IPROPI  = 34;   // DRV8876 IPROPI analog voltage (ADC1_CH6, input-only)
constexpr int PIN_ENC_A       = 32;   // CHR-GM25-370-ABHL Hall A (3.3V!)
constexpr int PIN_ENC_B       = 33;   // CHR-GM25-370-ABHL Hall B
constexpr int PIN_BTN_MANUAL  = 0;    // ESP32 onboard BOOT button
constexpr int PIN_STATUS_LED  = 2;    // ESP32 onboard blue LED

// Mechanical & DRV8876 IPROPI Defaults (CHR-GM25-370-ABHL 350RPM + 4:1 gear stage)
constexpr float    DRIVE_CIRCUMFERENCE_MM = 86.4f;  // 2*pi*13.75mm (2.5mm cord)
constexpr float    ENCODER_COUNTS_PER_REV = 937.0f; // 11 PPR * 21.3 gearbox * 4.0 external gears
constexpr float    MM_PER_COUNT           = DRIVE_CIRCUMFERENCE_MM / ENCODER_COUNTS_PER_REV;
// Pololu #4036 DRV8876 has R_IPROPI = 1 kOhm -> V_IPROPI ≈ 1.0 V/A (adjust if your carrier uses a different resistor)
constexpr float    IPROPI_VOLTS_PER_AMP   = 1.00f;
constexpr uint32_t INRUSH_BLANKING_MS     = 350;
constexpr uint32_t STALL_HOLD_MS          = 160;
constexpr uint32_t ENC_STALL_WINDOW_MS    = 220;
constexpr int32_t  ENC_STALL_MIN_COUNTS   = 6;
constexpr int32_t  BACKOFF_COUNTS         = 65;     // ~6 mm reverse relief after stall
constexpr int      PWM_MAX_DUTY           = 235;
constexpr int      PWM_CAL_DUTY           = 155;
constexpr int      PWM_RAMP_STEP          = 12;

// ===================== GLOBAL STATE =====================
WebServer server(80);
Preferences prefs;

volatile int32_t encCount = 0;
int32_t posOpenCounts  = 0;
int32_t posCloseCounts = 27000;  // ~2.5 m default until calibrated
int32_t targetCounts   = 0;
float   stallLimitMa   = 700.0f; // ~38 N tension cap on 350RPM + 4:1 gear stage

enum DriveState {
  STATE_IDLE,
  STATE_MOVING_TARGET,
  STATE_BACKOFF,
  STATE_CAL_OPEN,
  STATE_CAL_CLOSE
};

DriveState driveState = STATE_IDLE;
int        currentPwm = 0;
int        targetPwm  = 0;
uint32_t   moveStartMs = 0;
uint32_t   overcurrentStartMs = 0;
float      lastCurrentMa = 0.0f;
String     lastEvent = "Ready (DRV8876 Sleep)";
int        lastDir = 1;

// ===================== ENCODER ISR =====================
void IRAM_ATTR isrEncoderA() {
  if (digitalRead(PIN_ENC_B) == HIGH) encCount++;
  else encCount--;
}

// ===================== DRV8876 CURRENT SENSE (IPROPI) =====================
float readMotorCurrentMa() {
  // Average 8 ADC readings (millivolts via ESP32 calibrated eFuse curve)
  uint32_t mvSum = 0;
  for (int i = 0; i < 8; i++) {
    mvSum += analogReadMilliVolts(PIN_DRV_IPROPI);
  }
  float mv = mvSum / 8.0f;
  // I (mA) = (V_IPROPI_mV) / IPROPI_VOLTS_PER_AMP
  return mv / IPROPI_VOLTS_PER_AMP;
}

// ===================== DRV8876 MOTOR CONTROL (PH/EN MODE) =====================
void applyMotorPwm(int signedDuty) {
  signedDuty = constrain(signedDuty, -255, 255);
  if (signedDuty > 0) {
    digitalWrite(PIN_DRV_NSLEEP, HIGH);
    digitalWrite(PIN_DRV_PH, HIGH);
    ledcWrite(PIN_DRV_EN, signedDuty);
  } else if (signedDuty < 0) {
    digitalWrite(PIN_DRV_NSLEEP, HIGH);
    digitalWrite(PIN_DRV_PH, LOW);
    ledcWrite(PIN_DRV_EN, -signedDuty);
  } else {
    // Active brake (EN=0 while nSLEEP=HIGH brakes in DRV8876 PH/EN mode!)
    ledcWrite(PIN_DRV_EN, 0);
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
  posCloseCounts = prefs.getInt("close", 27000);
  stallLimitMa   = prefs.getFloat("stallMa", 700.0f);
  prefs.end();
}

void stopMotor(const String& reason) {
  targetPwm = 0;
  currentPwm = 0;
  applyMotorPwm(0);
  delay(40);
  // Put DRV8876 into ultra-low-power sleep (<1 uA) when idle!
  digitalWrite(PIN_DRV_NSLEEP, LOW);
  driveState = STATE_IDLE;
  overcurrentStartMs = 0;
  lastEvent = reason;
  digitalWrite(PIN_STATUS_LED, LOW);
  saveStateToNvs();
}

void startMove(DriveState newState, int pwmCmd, const String& label) {
  digitalWrite(PIN_DRV_NSLEEP, HIGH);
  delay(2);  // DRV8876 wake-up time (~1 ms max)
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
  lastEvent = reason + " (tension relief)";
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
<title>Smart Curtain Controller v2.0</title>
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
    <h1>스마트 커튼 드라이브 (DRV8876)</h1>
    <div class="stat">
      <div>위치: <span class="val" id="pct">--%</span></div>
      <div>전류(IPROPI): <span class="val" id="cur">-- mA</span></div>
      <div style="grid-column:span 2">상태: <span id="evt">Loading...</span></div>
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
    <label style="display:block;margin-top:14px">과부하 정지 전류 (mA): <b id="limv">700</b></label>
    <input type="range" min="300" max="1500" step="20" value="700" id="lim" oninput="limv.textContent=this.value" onchange="cmd('/set_limit?ma='+this.value)">
  </div>
<script>
function cmd(u){fetch(u).then(()=>poll());}
function poll(){
  fetch('/status').then(r=>r.json()).then(d=>{
    pct.textContent=d.pct.toFixed(1)+'%';
    cur.textContent=d.current_ma.toFixed(0)+' mA';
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
  pinMode(PIN_DRV_PH, OUTPUT);
  pinMode(PIN_DRV_NSLEEP, OUTPUT);
  pinMode(PIN_DRV_NFAULT, INPUT_PULLUP);
  pinMode(PIN_ENC_A, INPUT_PULLUP);
  pinMode(PIN_ENC_B, INPUT_PULLUP);
  pinMode(PIN_BTN_MANUAL, INPUT_PULLUP);
  pinMode(PIN_STATUS_LED, OUTPUT);

  digitalWrite(PIN_DRV_NSLEEP, LOW);  // Start asleep
  analogReadResolution(12);
  analogSetPinAttenuation(PIN_DRV_IPROPI, ADC_11db);  // Full 0..3.3V sensing range

  // 20 kHz ultrasonic PWM on DRV8876 EN pin (silent operation!)
  ledcAttach(PIN_DRV_EN, 20000, 8);
  ledcWrite(PIN_DRV_EN, 0);

  attachInterrupt(digitalPinToInterrupt(PIN_ENC_A), isrEncoderA, RISING);
  loadStateFromNvs();

  WiFi.mode(WIFI_AP_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  uint32_t t0 = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - t0 < 8000) delay(250);
  if (WiFi.status() != WL_CONNECTED) {
    WiFi.softAP(AP_SSID, AP_PASS);
    Serial.print("AP Mode IP: "); Serial.println(WiFi.softAPIP());
  } else {
    Serial.print("Wi-Fi IP: "); Serial.println(WiFi.localIP());
  }

  setupRoutes();
  server.begin();
}

void loop() {
  static uint32_t lastTickMs = 0;
  static uint32_t lastEncCheckMs = 0;
  static int32_t  lastEncCheckCount = 0;
  static bool     btnPrev = HIGH;
  static uint32_t btnDownMs = 0;

  server.handleClient();

  // Onboard BOOT button manual toggle
  bool btnNow = digitalRead(PIN_BTN_MANUAL);
  if (btnPrev == HIGH && btnNow == LOW) btnDownMs = millis();
  else if (btnPrev == LOW && btnNow == HIGH) {
    uint32_t held = millis() - btnDownMs;
    if (held > 3000) startMove(STATE_CAL_OPEN, -PWM_CAL_DUTY, "Button: Auto-Calibrating");
    else if (held > 50) {
      if (driveState != STATE_IDLE) stopMotor("Button: Stopped");
      else {
        bool goClose = (getPercentClosed() < 50.0f);
        targetCounts = goClose ? posCloseCounts : posOpenCounts;
        startMove(STATE_MOVING_TARGET, (targetCounts > encCount) ? PWM_MAX_DUTY : -PWM_MAX_DUTY,
                  goClose ? "Button: Closing" : "Button: Opening");
      }
    }
  }
  btnPrev = btnNow;

  // 50 Hz control & safety loop
  uint32_t now = millis();
  if (now - lastTickMs < 20) return;
  lastTickMs = now;

  if (driveState == STATE_IDLE) {
    lastCurrentMa = 0.0f;
    return;
  }

  // Hardware nFAULT immediate emergency trip
  if (digitalRead(PIN_DRV_NFAULT) == LOW) {
    stopMotor("DRV8876 Hardware nFAULT!");
    return;
  }

  // Soft-start PWM ramp
  if (currentPwm < targetPwm) currentPwm = min(targetPwm, currentPwm + PWM_RAMP_STEP);
  else if (currentPwm > targetPwm) currentPwm = max(targetPwm, currentPwm - PWM_RAMP_STEP);
  applyMotorPwm(currentPwm);

  lastCurrentMa = readMotorCurrentMa();

  // Target arrival check
  if (driveState == STATE_MOVING_TARGET || driveState == STATE_BACKOFF) {
    bool reached = (targetPwm > 0 && encCount >= targetCounts) ||
                   (targetPwm < 0 && encCount <= targetCounts);
    if (reached) {
      stopMotor(driveState == STATE_BACKOFF ? "Tension relieved" : "Target reached");
      return;
    }
  }

  // Dual-Layer Stall / Overcurrent Protection (DRV8876 IPROPI + Hall Encoder velocity check)
  if (driveState != STATE_BACKOFF && (now - moveStartMs > INRUSH_BLANKING_MS)) {
    bool stalled = false;
    String stallSrc = "";

    // Layer 1: DRV8876 IPROPI analog current threshold
    float activeThreshold = (driveState == STATE_CAL_OPEN || driveState == STATE_CAL_CLOSE)
                                ? (stallLimitMa * 0.78f)
                                : stallLimitMa;
    if (lastCurrentMa >= activeThreshold) {
      if (overcurrentStartMs == 0) overcurrentStartMs = now;
      if (now - overcurrentStartMs >= STALL_HOLD_MS) {
        stalled = true;
        stallSrc = "IPROPI overcurrent stop";
      }
    } else {
      overcurrentStartMs = 0;
    }

    // Layer 2: Hall Encoder mechanical stall detection
    if (now - lastEncCheckMs >= ENC_STALL_WINDOW_MS) {
      int32_t delta = abs(encCount - lastEncCheckCount);
      lastEncCheckMs = now;
      lastEncCheckCount = encCount;
      if (abs(currentPwm) >= PWM_CAL_DUTY && delta < ENC_STALL_MIN_COUNTS) {
        stalled = true;
        if (stallSrc.isEmpty()) stallSrc = "Encoder stall stop";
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
        triggerStallBackoff(stallSrc);
      }
    }
  } else {
    lastEncCheckMs = now;
    lastEncCheckCount = encCount;
  }
}
