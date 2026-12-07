# ESP32 Smart Curtain Controller Firmware

## Features
- **Smartphone Web UI (Wi-Fi STA + AP Fallback)**: Open (`0%`), Stop, Close (`100%`), exact percentage slider, and real-time motor current/voltage readout.
- **No External Rail Limit Switches Needed**: Uses the JGA25-370 built-in Hall quadrature encoder (`~0.10 mm/count`) combined with INA219 high-side current sensing.
- **Overcurrent Stall Auto-Stop & Tension Relief**: Immediately halts within `160 ms` if current exceeds the calibrated threshold (default `680 mA` ≈ `38 N` pull limit) and backs off `6 mm` to prevent curtain track or Dyneema cord damage.
- **Soft-Start Ultrasonic PWM (20 kHz)**: Silent operation and smooth torque ramp that eliminates housing kick/wobble.

## Setup (Arduino IDE 2.x)
1. Install **ESP32 Board Package** (Espressif Systems, v3.x).
2. Install Library via Library Manager: **`Adafruit INA219`**.
3. Open `esp32_curtain_controller.ino` and set `WIFI_SSID` and `WIFI_PASSWORD` (or leave default to connect directly to AP `SmartCurtain-Setup` / password `curtain1234` at `http://192.168.4.1`).
4. Connect ESP32 via the side USB-C window on the housing and upload!
5. Open the Web UI from your smartphone and run **자동 엔드스톱 보정 (Auto-Calibrate)** or manually jog and click **현재 위치 = 완전 열림 / 완전 닫힘**.
