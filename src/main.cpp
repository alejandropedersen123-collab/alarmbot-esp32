#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>
#include <FastLED.h>
#include <esp_timer.h>
#include "portal.h"

constexpr uint8_t SDA_PIN = 21, SCL_PIN = 22, TRIG = 5, ECHO = 18;
constexpr uint8_t BUZZER = 25, LED_PIN = 26, NUM_LEDS = 12, CANAL_AUDIO = 0;
// Counts at 50 Hz for 0 and 180 degrees: 571 and 2427 us, 10.3 us per degree.
// An MG90S turns only about 97 degrees between 1000 and 2000 us.
constexpr uint16_t SERVOMIN = 117, SERVOMAX = 497;
// Leg order is front left, front right, rear left and rear right.
constexpr uint8_t COXA[] = {0, 2, 4, 6}, TIBIA[] = {1, 3, 5, 7};
// Mirrored B/A/A/B mounts. Both rear knees face backward.
constexpr int8_t GIRO[] = {1, -1, 1, -1}, ELEVAR[] = {1, -1, -1, 1};
constexpr int8_t OFFSET[8] = {0, 0, 0, 0, 0, 0, 0, 0};  // Degrees per channel
Adafruit_PWMServoDriver pwm(0x40);
CRGB leds[NUM_LEDS];
// The white shell uses a blue and cyan pulse. Disable this option
// for a yellow and green idle pulse and a steady green walking light.
constexpr bool OJO_CIAN = true;
const CRGB AMARILLO(0xfadc31), VERDE(0x68b282), LILA(0xe188fc);

bool iniciarPatas() {
  if (!Wire.begin(SDA_PIN, SCL_PIN) || !pwm.begin()) return false;
  Wire.setTimeOut(10);
  pwm.setPWMFreq(50);
  for (uint8_t i = 0; i < 8; ++i) {
    if (pwm.setPWM(i, 0, 4096)) return false;
  }
  return true;
}

bool posicion(uint8_t canal, int desplazamiento) {
  static int anterior[8] = {};
  int grados = constrain(90 + OFFSET[canal] + desplazamiento, 60, 120);
  if (anterior[canal]) grados = constrain(grados, anterior[canal]-3, anterior[canal]+3);
  if (anterior[canal] == grados) return true;
  int ancho = SERVOMIN + (grados * (SERVOMAX - SERVOMIN) + 90) / 180;
  if (pwm.setPWM(canal, 0, ancho)) return false;
  anterior[canal] = grados;
  return true;
}

bool mover(const Control &c, uint32_t t) {
  for (int i = 0; i < 4; ++i) {
    int x, z;
    c.paso(i, t, x, z);
    if (!posicion(COXA[i], GIRO[i]*x) || !posicion(TIBIA[i], ELEVAR[i]*z)) return false;
  }
  return true;
}

// Capture both ECHO edges so the main loop never waits for a return.
portMUX_TYPE ecoMux = portMUX_INITIALIZER_UNLOCKED;
volatile bool armado = false, alto = false, recibido = false;
volatile uint32_t subida = 0, anchoEco = 0;
esp_timer_handle_t finPulso = nullptr;

void IRAM_ATTR flanco() {
  portENTER_CRITICAL_ISR(&ecoMux);
  if (armado) {
    uint32_t ahora = micros();
    if (digitalRead(ECHO)) {
      subida = ahora;
      alto = true;
    } else if (alto) {
      anchoEco = ahora - subida;
      recibido = true;
      armado = false;
    }
  }
  portEXIT_CRITICAL_ISR(&ecoMux);
}

void bajarTrig(void *) { digitalWrite(TRIG, LOW); }

void sonar(uint32_t ms) {
  static uint32_t ultimo = 0, disparo = 0;
  static bool pendiente = false;
  if (!finPulso) return;
  if (pendiente) {
    portENTER_CRITICAL(&ecoMux);
    bool fin = recibido || micros() - disparo >= 30000;
    uint32_t ancho = recibido ? anchoEco : 0;
    if (fin) armado = false;
    portEXIT_CRITICAL(&ecoMux);
    if (!fin) return;
    pendiente = false;
    if (ancho < 116 || ancho > 23200) ancho = 0;
    portENTER_CRITICAL(&cerrojo);
    // Truncate to mm so a range below 40 cm never displays as 40.0.
    panel.mm = ancho ? int(ancho * 10 / 58) : -1;
    panel.control.medir(ancho, micros());
    portEXIT_CRITICAL(&cerrojo);
  }
  if (ms - ultimo < 70) return;
  ultimo = ms;
  portENTER_CRITICAL(&ecoMux);
  alto = recibido = false;
  armado = true;
  disparo = micros();
  portEXIT_CRITICAL(&ecoMux);
  pendiente = true;
  digitalWrite(TRIG, HIGH);
  if (esp_timer_start_once(finPulso, 12) != ESP_OK) bajarTrig(nullptr);
}

void senales(const Control &c, uint32_t t, uint32_t ms) {
  static uint32_t ultimo = 0;
  static Estado previo = IDLE;
  static unsigned tono = 0;
  if (c.estado == previo && ms - ultimo < 15) return;
  ultimo = ms;
  previo = c.estado;
  unsigned hz = 0;
  if (c.estado == ALERT_PHASE || c.estado == WINDUP_PHASE) {
    uint32_t u = t + (c.estado == WINDUP_PHASE ? 500 : 0);
    // Integrate the flash rate as it rises from 2 to 8 Hz in one second.
    bool luz = ((4000*u + 6*u*u) / 1000000) % 2 == 0;
    CRGB color = c.estado == ALERT_PHASE ? AMARILLO : LILA;
    if (!luz) color.nscale8_video(32);
    fill_solid(leds, NUM_LEDS, color);
    hz = 700 + 2*u;
  } else if (c.estado == ALARM_TRIGGERED) {
    for (int i = 0; i < NUM_LEDS; ++i) {
      leds[i] = ((i + t/200) % 2) ? LILA : CRGB(0xff0000);
    }
    hz = (t/200)%2 ? 2100 : 2800;
  } else {
    uint8_t pulso = sin8(uint8_t(ms / 12));
    CRGB color = OJO_CIAN ? blend(CRGB(0x0099fc), CRGB(0x70f7ff), pulso)
                          : (c.marcha() ? VERDE : blend(AMARILLO, VERDE, pulso));
    color.nscale8_video(65 + pulso/2);
    fill_solid(leds, NUM_LEDS, color);
  }
  if (hz != tono) {
    ledcWriteTone(CANAL_AUDIO, hz);
    tono = hz;
  }
  FastLED.show();
}

bool busOK;
void setup() {
  Serial.begin(115200);
  pinMode(TRIG, OUTPUT);
  digitalWrite(TRIG, LOW);
  pinMode(ECHO, INPUT);
  attachInterrupt(digitalPinToInterrupt(ECHO), flanco, CHANGE);
  esp_timer_create_args_t args = {};
  args.callback = bajarTrig;
  args.name = "trig";
  if (esp_timer_create(&args, &finPulso) != ESP_OK) Serial.println("Sonar offline");
  ledcSetup(CANAL_AUDIO, 1000, 10);
  ledcAttachPin(BUZZER, CANAL_AUDIO);
  FastLED.addLeds<WS2812B, LED_PIN, GRB>(leds, NUM_LEDS);
  FastLED.setBrightness(90);
  FastLED.setMaxPowerInVoltsAndMilliamps(5, 400);
  busOK = iniciarPatas();
  if (!busOK) {
    panel.motores = -1;
    Serial.println("PCA9685 not found. Walking disabled.");
  }
  if (!iniciarPortal()) Serial.println("Wi-Fi controller failed to start.");
}

void loop() {
  static uint32_t ultimoPaso = 0;
  static uint8_t centrados = 0;
  uint32_t ms = millis();
  sonar(ms);
  portENTER_CRITICAL(&cerrojo);
  uint32_t us = micros();
  panel.control.actualizar(us);
  Control c = panel.control;
  portEXIT_CRITICAL(&cerrojo);
  uint32_t t = (us - c.inicio) / 1000;
  senales(c, t, ms);

  // Stagger startup. Enable the remote once all eight servos are centered.
  if (!busOK || ms - ultimoPaso < (centrados < 8 ? 250u : 20u)) return;
  ultimoPaso = ms;
  if (centrados < 8) busOK = posicion(centrados++, 0);
  else busOK = mover(c, t);
  portENTER_CRITICAL(&cerrojo);
  panel.motores = busOK ? int(centrados == 8) : -1;
  if (!busOK && panel.control.marcha()) panel.control.ordenar(IDLE, micros());
  portEXIT_CRITICAL(&cerrojo);
  if (!busOK) Serial.println("Servo error. Disconnect V+ and check I2C.");
}
