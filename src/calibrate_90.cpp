#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>

Adafruit_PWMServoDriver pwm(0x40);
constexpr uint16_t CENTRO = 307;  // Nominal 1500 us at 50 Hz, no offsets
uint8_t canal = 0;
uint32_t ultimo = 0;
bool listo = false;

void setup() {
  Serial.begin(115200);
  if (!Wire.begin(21, 22) || !pwm.begin()) {
    Serial.println("I2C failed. Check the PCA9685 and reset.");
    return;
  }
  pwm.setPWMFreq(50);
  for (uint8_t i = 0; i < 8; ++i) {
    if (pwm.setPWM(i, 0, 4096)) {
      Serial.println("Could not disable outputs. Disconnect V+.");
      return;
    }
  }
  listo = true;
  ultimo = millis();
}

void loop() {
  if (!listo || canal == 8 || millis() - ultimo < 300) return;
  ultimo = millis();
  // The PCA holds the previously centered channels in position.
  if (pwm.setPWM(canal, 0, CENTRO)) {
    listo = false;
    Serial.println("Write failed. Disconnect V+ and check the bus.");
    return;
  }
  Serial.printf("CH%u at nominal 90 degrees\n", canal);
  if (++canal == 8) Serial.println("Centering complete. Disconnect power before assembly.");
}
