// Off-Grid Solar Thermal Brooder - controller (ESP32, Arduino core)
// First working version of the control logic in drawing BRD-009.
// Status: compiles against the libraries listed below; not yet bench-tested.
//
// Libraries: OneWire, DallasTemperature, Adafruit_SHT31, RTClib
#include <Wire.h>
#include <OneWire.h>
#include <DallasTemperature.h>
#include <Adafruit_SHT31.h>
#include <RTClib.h>

// ---------------- pins (BRD-009)
const int PIN_ONEWIRE = 4;    // TT1 store, TT2 flow, TT4 outdoor, TT5 collector header
const int PIN_NH3     = 34;   // MQ-137 analogue
const int PIN_VBAT    = 35;   // battery divider 100k/22k
const int PIN_FAN_REC = 25;   // F1 recirculation (PWM)
const int PIN_FAN_HRV = 26;   // F4 + F5 (PWM)
const int PIN_FAN_BST = 27;   // F3 boost (PWM)
const int PIN_PUMP    = 16;   // P1 MOSFET
const int PIN_LED     = 17;   // lamp MOSFET
const int PIN_PUMP2   = 18;   // P2 solar-loop pump MOSFET
const int PIN_ALARM   = 19;

// ---------------- settings (brooder/params.py)
const float SET_DAY[]  = {0, 6, 14, 21};   // 36 C at placement, -1 C/day to 30 C on day 6
const float SET_C[]    = {36.0, 30.0, 28.0, 26.0};
const float HEAT_ON_K  = 0.5;   // heat call below Tset - 0.5
const float HEAT_OFF_K = 0.3;   // stop above Tset + 0.3
const float COOL_START = 0.5;   // ventilation ramps between Tset+0.5 ...
const float COOL_FULL  = 2.0;   // ... and Tset+2.0
const float LOOP_ON_K  = 6.0;   // P2 on when header is 6 K above the store
const float LOOP_OFF_K = 2.0;   // P2 off below 2 K
const float FIRE_ALARM = 45.0;  // store below this at 17:00 or 05:00: light the fire
const float V_LOW      = 11.8;
const float STORE_MAX  = 90.0;  // stop the solar loop near boiling

OneWire ow(PIN_ONEWIRE);
DallasTemperature ds(&ow);
Adafruit_SHT31 sht;
RTC_DS3231 rtc;
DateTime placement;            // chick placement time, set from serial "P" command
bool heatOn = false;
bool loopOn = false;

float interp(float d, const float* x, const float* y, int n) {
  if (d <= x[0]) return y[0];
  for (int i = 1; i < n; i++)
    if (d <= x[i]) return y[i-1] + (y[i] - y[i-1]) * (d - x[i-1]) / (x[i] - x[i-1]);
  return y[n-1];
}

float minVentFraction(float day) {
  // CO2-based minimum ventilation, 4.4 m3/h at day 0 to 45 m3/h at day 21,
  // expressed as a fraction of the 120 m3/h maximum (sim 01)
  const float D[] = {0, 7, 14, 21}, V[] = {4.4, 13.6, 28.1, 45.4};
  return interp(day, D, V, 4) / 120.0;
}

float lightHours(int day) {
  if (day < 4) return 23;
  if (day < 8) return 23 - (day - 3) * 0.75;
  return 18;
}

void pwm(int pin, float frac) { analogWrite(pin, (int)(constrain(frac, 0, 1) * 255)); }

float batteryVolts() { return analogRead(PIN_VBAT) / 4095.0 * 3.3 * (122.0 / 22.0); }

void setup() {
  Serial.begin(115200);
  pinMode(PIN_PUMP, OUTPUT); pinMode(PIN_LED, OUTPUT);
  pinMode(PIN_PUMP2, OUTPUT); pinMode(PIN_ALARM, OUTPUT);
  Wire.begin(21, 22);
  ds.begin(); sht.begin(0x44); rtc.begin();
  placement = rtc.now();
  Serial.println("t_s,day,Tset,Tair,RH,Tstore,Tflow,Theader,Vbat,heat,vent,light,loop,fire_alarm");
}

void loop() {
  DateTime now = rtc.now();
  if (Serial.available() && Serial.read() == 'P') placement = now;   // new batch
  float day = (now.unixtime() - placement.unixtime()) / 86400.0;
  float Tset = interp(day, SET_DAY, SET_C, 4);

  ds.requestTemperatures();
  float Tstore = ds.getTempCByIndex(0), Tflow = ds.getTempCByIndex(1);
  float Theader = ds.getTempCByIndex(3);
  float Tair = sht.readTemperature(), RH = sht.readHumidity();
  float Vbat = batteryVolts();

  // heating: hysteresis around the set-point, only if the store is warmer
  if (Tair < Tset - HEAT_ON_K) heatOn = true;
  else if (Tair > Tset + HEAT_OFF_K) heatOn = false;
  bool canHeat = heatOn && (Tstore > Tair + 3.0) && (Vbat > V_LOW);
  digitalWrite(PIN_PUMP, canHeat);
  pwm(PIN_FAN_REC, canHeat ? 1.0 : 0.0);

  // ventilation: CO2 minimum, ramped up for cooling, HRV bypassed by F3
  float x = constrain((Tair - Tset - COOL_START) / (COOL_FULL - COOL_START), 0, 1);
  float vent = minVentFraction(day) + x * (1 - minVentFraction(day));
  pwm(PIN_FAN_HRV, max(vent, 0.25f));      // small fans stall below ~25 % PWM
  pwm(PIN_FAN_BST, x > 0.3 ? x : 0);

  // photoperiod: dark period starts at 22:00
  float h = now.hour() + now.minute() / 60.0;
  float dark = 24 - lightHours((int)day);
  float end = fmod(22 + dark, 24);
  bool light = dark <= 0 || !((h >= 22) || (h < end));
  digitalWrite(PIN_LED, light);

  // solar loop: differential control between collector header and store
  if (Theader > Tstore + LOOP_ON_K) loopOn = true;
  else if (Theader < Tstore + LOOP_OFF_K) loopOn = false;
  bool loop = loopOn && (Tstore < STORE_MAX) && (Vbat > V_LOW);
  digitalWrite(PIN_PUMP2, loop);

  // firewood back-up is manual: raise the alarm at the evening and early-morning rounds
  bool fireAlarm = (now.hour() == 17 || now.hour() == 5) && (Tstore < FIRE_ALARM);

  // alarms
  bool alarm = (Tair < Tset - 2) || (Vbat < V_LOW) || fireAlarm;
  digitalWrite(PIN_ALARM, alarm);

  Serial.printf("%lu,%.2f,%.1f,%.2f,%.1f,%.1f,%.1f,%.1f,%.2f,%d,%.2f,%d,%d,%d\n",
                (unsigned long)now.unixtime(), day, Tset, Tair, RH, Tstore, Tflow, Theader, Vbat,
                canHeat, vent, light, loop, fireAlarm);
  delay(30000);   // 30 s control step
}
