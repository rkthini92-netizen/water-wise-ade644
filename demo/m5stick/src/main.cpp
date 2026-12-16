/*
  Water Wise – field node on a real M5Stack StickS3, with stand-in sensors
  ------------------------------------------------------------------------
  Real      : the ESP32-S3 board, screen, buttons, Wi-Fi, Open-Meteo forecast, AWD rule, ThingSpeak upload
  Stand-ins : real on-board sensors play the field sensors we do not have
              tilt (motion sensor) = water level (JSN-SR04T): flat = soil surface, tilt = higher / lower
              microphone           = rain sensor (FC-37): a sustained loud sound = rain
  Simulated : soil moisture (follows the level), water delivered and the inlet slide gate
  AUTO mode : the level comes from a small paddy water balance instead (Assignment 1, Appendix H):
              storage += rain + irrigation - Kc x ET0 - seepage, run at 1 simulated day = 12 s.
  Buttons   : click A or B = rain on/off by hand    double-click = TILT / AUTO mode
              hold A = keep-flooded stage on/off    hold B = set the current tilt as "flat"
*/
#include <M5Unified.h>
#include <WiFi.h>
#include <HTTPClient.h>
#include <WiFiClientSecure.h>
#include <WiFiManager.h>
#include "secrets.h"

// ---- Rule and field parameters (Assignment 1, Tables H1 and H2) ----
const float TUBE_BOTTOM_MM   = -300;   // deepest readable level in the AWD tube
const float TRIGGER_AWD_MM   = -150;   // safe AWD: 15 cm below the surface
const float TRIGGER_FLOOD_MM = 0;      // keep-flooded stages: soil surface
const float REFLOOD_MM       = 50;     // re-flood to about 5 cm
const float BUND_LIMIT_MM    = 150;    // bund overflow depth
const float KC               = 1.10;   // rice, crop period
const float SEEPAGE_MM_DAY   = 2.0;    // seepage + percolation
const float STORAGE_COEFF    = 0.15;   // water stored per mm of level below the surface
const float DELIVERY_MM_DAY  = 22.46;  // delivery capacity to the field
const float LITRES_PER_MM    = 21200;  // 2.12 ha farm

// ---- Demo settings (assumed, not from the report) ----
const float SIM_RAIN_MM_DAY = 40;      // rain while the simulated rain sensor is wet
const float NOISE_MM        = 10;      // sensor noise, one standard deviation (Table H7b test value)
const float MAX_OPEN_DAYS   = 6;       // simulated days before the max-open alert
const float DEG_FULL_SCALE  = 20;      // tilt that reaches the top or bottom of the gauge
const float RAIN_SOUND_X    = 4;       // rain = this many times louder than the quiet background
const unsigned long RAIN_ON_MS  = 700;     // loud for this long switches rain on
const unsigned long RAIN_OFF_MS = 4000;    // quiet for this long switches it off
const unsigned long HOUR_MS     = 500;     // one simulated hour
const unsigned long LOG_MS      = 5000;
const unsigned long FORECAST_MS = 600000;
const unsigned long FORECAST_RETRY_MS = 30000;   // until the first forecast has loaded
const unsigned long TS_MS       = 20000;   // ThingSpeak free plan: at least 15 s apart

// ---- Field inputs ----
bool  autoMode = false;                // false = tilt sets the level, true = water balance
float storageMm = -15;                 // AUTO mode: = water level 10 cm below the surface
float tiltDeg = 0, tiltZero = 0;
float soundRms = 0, soundQuiet = 0;
bool  micRain = false, handRain = false, raining = false;
int   quietFrames = 0;
unsigned long loudSince = 0, lastLoud = 0;
int16_t micBuf[512];

// ---- Node state ----
float rain48 = 0, et0_48 = 8.2;        // mm, today + tomorrow; ET0 default = ERA5 average until the forecast arrives
bool  forecastOk = false, keepFlooded = false, gateOpen = false, lockout = false;
float level = 0, projected = 0, openDays = 0, litres = 0;
int   soil = 0, code = 0, lastTsStatus = 0;
const char *decision = "STARTING";
unsigned long lastHour = 0, lastLog = 0, lastForecast = 0, lastUpload = 0;

M5Canvas canvas(&M5.Display);

float toStorage(float lvl) { return lvl >= 0 ? lvl : lvl * STORAGE_COEFF; }
float toLevel(float sto)   { return sto >= 0 ? sto : sto / STORAGE_COEFF; }

float gaussian() {
  float u = random(1, 10000) / 10000.0f, v = random(0, 10000) / 10000.0f;
  return sqrtf(-2 * logf(u)) * cosf(2 * PI * v);
}

// Sum of the first two values in the "key":[ array of an Open-Meteo reply (today + tomorrow)
float sumFirstTwo(const String &body, const char *key) {
  String tag = String("\"") + key + "\":[";
  int k = body.indexOf(tag);
  if (k < 0) return -1;
  int s = k + tag.length(), e = body.indexOf(']', s);
  String arr = body.substring(s, e);
  int c1 = arr.indexOf(',');
  return arr.substring(0, c1).toFloat() + arr.substring(c1 + 1, arr.indexOf(',', c1 + 1)).toFloat();
}

void fetchForecast() {
  if (WiFi.status() != WL_CONNECTED) return;
  WiFiClientSecure client;
  client.setInsecure();
  HTTPClient http;
  String url = "https://api.open-meteo.com/v1/forecast?latitude=6.22&longitude=100.31"
               "&daily=precipitation_sum,et0_fao_evapotranspiration&forecast_days=3&timezone=Asia%2FSingapore";
  if (!http.begin(client, url)) return;
  int status = http.GET();
  if (status == 200) {
    String body = http.getString();
    float r = sumFirstTwo(body, "precipitation_sum");
    float e = sumFirstTwo(body, "et0_fao_evapotranspiration");
    if (r >= 0 && e >= 0) { rain48 = r; et0_48 = e; forecastOk = true; }
  }
  Serial.printf("[forecast] HTTP %d: 48 h rain %.1f mm, 48 h ET0 %.1f mm\n", status, rain48, et0_48);
  http.end();
}

void uploadThingSpeak() {
  if (strlen(TS_WRITE_KEY) == 0 || WiFi.status() != WL_CONNECTED) return;
  char data[200];   // snprintf, because String(x, 0) pads single digits with a space
  snprintf(data, sizeof(data),
           "api_key=%s&field1=%.0f&field2=%d&field3=%d&field4=%d&field5=%.0f&field6=%.1f&field7=%.0f&field8=%d",
           TS_WRITE_KEY, level, soil, raining ? 1 : 0, gateOpen ? 1 : 0, litres, rain48, projected, code);
  WiFiClientSecure client;
  client.setInsecure();
  HTTPClient http;
  if (!http.begin(client, "https://api.thingspeak.com/update")) return;
  http.addHeader("Content-Type", "application/x-www-form-urlencoded");
  lastTsStatus = http.POST(String(data));
  String entry = lastTsStatus == 200 ? http.getString() : "0";
  Serial.printf("[thingspeak] HTTP %d, entry %s\n", lastTsStatus, entry.c_str());
  if (entry == "0") lastTsStatus = -1;               // ThingSpeak answers 0 when it rejects an update
  http.end();
}

// Tilt of the long side, smoothed; works lying flat or held upright
void readTilt() {
  float ax, ay, az;
  if (!M5.Imu.update() || !M5.Imu.getAccel(&ax, &ay, &az)) return;
  float g = sqrtf(ax * ax + ay * ay + az * az);
  if (g < 0.1f) return;
  tiltDeg += 0.1f * (asinf(constrain(ay / g, -1.0f, 1.0f)) * 180 / PI - tiltDeg);
}

// Loudness against a slowly learned quiet background; sustained loud sound = rain
void readSound() {
  if (!M5.Mic.isEnabled() || M5.Mic.isRecording()) return;
  float mean = 0, sq = 0;
  for (int16_t v : micBuf) mean += v;
  mean /= 512;
  for (int16_t v : micBuf) sq += (v - mean) * (v - mean);
  soundRms = sqrtf(sq / 512);
  M5.Mic.record(micBuf, 512, 16000);

  unsigned long now = millis();
  if (soundRms < 1) return;                                  // no samples yet
  if (quietFrames < 100) {                                   // first ~3 s: learn the room noise
    if (++quietFrames > 20) soundQuiet = soundQuiet == 0 ? soundRms : soundQuiet + 0.1f * (soundRms - soundQuiet);
    return;
  }
  soundQuiet = max(soundQuiet + 0.0005f * (soundRms - soundQuiet), 20.0f);  // follow slow changes in the room
  bool loud = soundRms > RAIN_SOUND_X * soundQuiet;
  if (loud) {
    if (now - lastLoud > 500) loudSince = now;
    lastLoud = now;
    if (now - loudSince >= RAIN_ON_MS) micRain = true;
  } else {
    if (now - lastLoud > RAIN_OFF_MS) micRain = false;
  }
}

// One demo step (= one simulated hour): water level from the tilt, or from the water balance in AUTO mode
void readField() {
  raining = micRain || handRain;
  if (gateOpen) { litres += DELIVERY_MM_DAY / 24 * LITRES_PER_MM; openDays += 1 / 24.0f; }
  if (autoMode) {
    float daily = -KC * et0_48 / 2 - SEEPAGE_MM_DAY;
    if (raining)  daily += SIM_RAIN_MM_DAY;
    if (gateOpen) daily += DELIVERY_MM_DAY;
    storageMm = constrain(storageMm + daily / 24, toStorage(TUBE_BOTTOM_MM), BUND_LIMIT_MM);
    level = max(toLevel(storageMm) + NOISE_MM * gaussian(), TUBE_BOTTOM_MM);
  } else {
    float t = constrain((tiltDeg - tiltZero) / DEG_FULL_SCALE, -1.0f, 1.0f);
    level = t >= 0 ? t * BUND_LIMIT_MM : -t * TUBE_BOTTOM_MM;
    storageMm = toStorage(level);                            // AUTO continues from here
  }
  soil = level >= 0 ? 100 : 100 + level / 10;                // saturated when ponded, 70 % at the tube bottom
}

// AWD rule with the 48 h projection (Table H2). Decision codes:
// 0 no action, 1 irrigate, 2 skip (rain), 3 max-open alert, 4 bund limit
void decide() {
  float trigger = keepFlooded ? TRIGGER_FLOOD_MM : TRIGGER_AWD_MM;
  float loss48 = KC * et0_48 + 2 * SEEPAGE_MM_DAY;
  projected = toLevel(toStorage(level) + rain48 - loss48);
  float projectedDry = toLevel(toStorage(level) - loss48);
  bool belowNow = level < trigger, belowSoon = projected < trigger;
  if (lockout && level >= REFLOOD_MM) lockout = false;

  if (level >= BUND_LIMIT_MM)                       { decision = "BUND LIMIT";     code = 4; }
  else if (lockout || (gateOpen && openDays > MAX_OPEN_DAYS)) { decision = "OPEN TOO LONG"; code = 3; lockout = true; }
  else if (gateOpen && level < REFLOOD_MM)          { decision = "FILLING";        code = 1; }
  else if (gateOpen)                                { decision = "TARGET REACHED"; code = 0; }
  else if (!belowNow && !belowSoon && projectedDry < trigger) { decision = "SKIP: FORECAST"; code = 2; }
  else if (!belowNow && !belowSoon)                 { decision = "LEVEL OK";       code = 0; }
  else if (!belowNow && raining)                    { decision = "SKIP: RAINING";  code = 2; }
  else                                              { decision = "IRRIGATE";       code = 1; }

  bool open = code == 1;
  if (open != gateOpen) {
    gateOpen = open;
    openDays = 0;
    Serial.printf("[gate] %s (%s) at level %.0f mm\n", open ? "OPEN" : "CLOSED", decision, level);
  }
}

void draw() {
  canvas.fillSprite(TFT_BLACK);
  canvas.setTextColor(TFT_CYAN);
  canvas.setFont(&fonts::Font2);
  canvas.drawString("WATER WISE  P02", 6, 2);
  canvas.setTextColor(TFT_ORANGE);
  canvas.drawRightString(autoMode ? "AUTO (model)" : "TILT + MIC", 234, 2);

  // Tube gauge: -300 mm to +150 mm, brown = soil, white = surface, red = trigger
  const int gx = 8, gy = 24, gw = 26, gh = 104;
  auto yOf = [&](float mm) { return gy + (int)((BUND_LIMIT_MM - constrain(mm, TUBE_BOTTOM_MM, BUND_LIMIT_MM)) / 450 * gh); };
  canvas.fillRect(gx, yOf(0), gw, gy + gh - yOf(0), canvas.color565(90, 60, 30));
  canvas.fillRect(gx + 6, yOf(level), gw - 12, gy + gh - yOf(level), TFT_BLUE);
  canvas.drawRect(gx, gy, gw, gh, TFT_DARKGREY);
  canvas.drawFastHLine(gx - 3, yOf(0), gw + 6, TFT_WHITE);
  canvas.drawFastHLine(gx - 3, yOf(keepFlooded ? TRIGGER_FLOOD_MM : TRIGGER_AWD_MM), gw + 6, TFT_RED);

  char line[48];
  canvas.setTextColor(TFT_WHITE);
  canvas.setFont(&fonts::Font4);
  snprintf(line, sizeof(line), "%.1f cm", level / 10);
  canvas.drawString(line, 46, 22);
  canvas.setTextColor(gateOpen ? TFT_GREEN : TFT_LIGHTGREY);
  canvas.drawRightString(gateOpen ? "OPEN" : "SHUT", 234, 22);
  canvas.setTextColor(code == 1 ? TFT_GREEN : code >= 3 ? TFT_RED : TFT_YELLOW);
  canvas.drawString(decision, 46, 48);

  canvas.setFont(&fonts::Font2);
  canvas.setTextColor(TFT_WHITE);
  snprintf(line, sizeof(line), "48h rain %.1f mm (%s)", rain48, forecastOk ? "live" : "none");
  canvas.drawString(line, 46, 76);
  if (raining) canvas.fillRoundRect(42, 92, 74, 18, 4, TFT_BLUE);
  canvas.drawString(raining ? "Rain: WET" : "Rain: dry", 46, 93);
  snprintf(line, sizeof(line), "Used %.0f m3", litres / 1000);
  canvas.drawString(line, 126, 93);
  canvas.setTextColor(TFT_LIGHTGREY);
  snprintf(line, sizeof(line), "WiFi %s  Cloud %s  %s", WiFi.status() == WL_CONNECTED ? "ok" : "--",
           lastTsStatus == 200 ? "ok" : lastTsStatus == 0 ? ".." : "ERR", keepFlooded ? "FLOOD" : "AWD");
  canvas.drawString(line, 46, 111);
  canvas.pushSprite(0, 0);
}

void message(const char *a, const char *b, const char *c) {
  canvas.fillSprite(TFT_BLACK);
  canvas.setTextColor(TFT_WHITE);
  canvas.setFont(&fonts::Font4);
  canvas.drawString(a, 6, 10);
  canvas.setFont(&fonts::Font2);
  canvas.drawString(b, 6, 50);
  canvas.drawString(c, 6, 72);
  canvas.pushSprite(0, 0);
}

void setup() {
  auto cfg = M5.config();
  M5.begin(cfg);
  Serial.begin(115200);
  M5.Display.setRotation(1);
  canvas.createSprite(M5.Display.width(), M5.Display.height());
  randomSeed(esp_random());
  M5.Speaker.end();                                          // microphone and speaker share the audio chip
  M5.Mic.begin();
  Serial.printf("[board] id %d, motion sensor %s, microphone %s\n", (int)M5.getBoard(),
                M5.Imu.isEnabled() ? "ok" : "missing", M5.Mic.isEnabled() ? "ok" : "missing");

  // Uses the Wi-Fi saved on the board; otherwise opens a setup hotspot for 3 minutes, then runs offline
  message("Water Wise", "Connecting to Wi-Fi...", "");
  WiFi.mode(WIFI_STA);
  WiFiManager wm;
  wm.setConfigPortalTimeout(180);
  wm.setAPCallback([](WiFiManager *) {
    Serial.println("[wifi] setup hotspot: WaterWise-Setup, http://192.168.4.1");
    message("Wi-Fi setup", "Join hotspot: WaterWise-Setup", "Then open 192.168.4.1");
  });
  bool ok = wm.autoConnect("WaterWise-Setup");
  Serial.printf("[wifi] %s\n", ok ? "connected" : "offline, sensor-only rule");
  fetchForecast();
  lastForecast = millis();
}

void loop() {
  M5.update();
  if (M5.BtnA.wasSingleClicked() || M5.BtnB.wasSingleClicked()) handRain = !handRain;
  if (M5.BtnA.wasHold())    keepFlooded = !keepFlooded;
  if (M5.BtnA.wasDoubleClicked() || M5.BtnB.wasDoubleClicked()) autoMode = !autoMode;
  if (M5.BtnB.wasHold())    tiltZero = tiltDeg;
  readTilt();
  readSound();

  unsigned long now = millis();
  if (now - lastHour >= HOUR_MS) {
    lastHour = now;
    readField();
    decide();
    draw();
  }
  if (now - lastLog >= LOG_MS) {
    lastLog = now;
    Serial.printf("{\"id\":\"P02\",\"src\":\"%s\",\"lvl\":%.0f,\"sm\":%d,\"rn\":%d,\"gate\":%d,\"proj\":%.0f,\"decision\":\"%s\"}\n",
                  autoMode ? "auto" : "tilt", level, soil, raining ? 1 : 0, gateOpen ? 1 : 0, projected, decision);
    Serial.printf("[sensors] tilt %.1f deg, sound %.0f (quiet %.0f)\n", tiltDeg - tiltZero, soundRms, soundQuiet);
  }
  if (now - lastForecast >= (forecastOk ? FORECAST_MS : FORECAST_RETRY_MS)) { fetchForecast(); lastForecast = millis(); }
  if (now - lastUpload >= TS_MS)         { lastUpload = now; uploadThingSpeak(); }
  delay(5);
}
