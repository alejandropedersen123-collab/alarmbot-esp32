#pragma once
#include <stdint.h>

enum Estado : uint8_t {
  IDLE, WALK_FORWARD, TURN_LEFT, TURN_RIGHT,
  ALERT_PHASE, WINDUP_PHASE, ALARM_TRIGGERED, WALK_BACKWARD
};

constexpr uint32_t FASE_US = 500000;
constexpr uint32_t CICLO_MS = 1440;
constexpr uint32_t MAX_SIN_MANDO_US = 450000;

inline bool esDireccion(Estado e) {
  return e == WALK_FORWARD || e == WALK_BACKWARD || e == TURN_LEFT || e == TURN_RIGHT;
}

struct Control {
  Estado estado = IDLE;
  uint32_t inicio = 0;
  bool cerca = false;
  uint8_t libres = 0;
  uint32_t turno = 1;      // Reject messages still in transit after release or stop.
  uint32_t piloto = 0;     // Identifier of the active press.
  uint32_t ultimo = 0;

  bool marcha() const { return esDireccion(estado); }
  bool alarma() const { return estado != IDLE && !marcha(); }

  // Each leg gets 360 ms to lift, swing and land.
  // The other three push slowly in the opposite direction.
  void paso(int i, uint32_t ms, int &x, int &z) const {
    constexpr int ordenPatas[] = {0, 2, 3, 1};
    x = z = 0;
    if (!marcha()) return;
    int f = (ms + CICLO_MS - ordenPatas[i] * 360) % CICLO_MS;
    z = f < 80 ? 12*f/80 : f < 280 ? 12 : f < 360 ? 12*(360-f)/80 : 0;
    x = f < 80 ? -14 : f < 280 ? -14 + (f-80)*28/200 :
        f < 360 ? 14 : 14 - (f-360)*28/1080;
    // The rear legs spread farther out. At 59 and 31 degrees, the lateral
    // lever arms are 30.9 and 70.9 mm. A front swing of +/-14 degrees and
    // a rear swing of +/-6 degrees give about 15 mm of travel on both pairs.
    if (i >= 2) x = (x*6 + (x >= 0 ? 7 : -7))/14;
    bool izquierda = (i % 2 == 0);
    if (estado == WALK_BACKWARD || (estado == TURN_LEFT && izquierda) ||
        (estado == TURN_RIGHT && !izquierda)) x = -x;
  }

  void cambiar(Estado destino, uint32_t us) {
    if (!esDireccion(destino)) {
      ++turno;
      piloto = 0;
    }
    estado = destino;
    inicio = us;
  }

  // Global stop and alarm test. The remote cannot skip alarm phases.
  bool ordenar(Estado orden, uint32_t us) {
    if (orden == IDLE || (orden == ALERT_PHASE && !alarma())) {
      cambiar(orden, us);
      return true;
    }
    return false;
  }

  // Use the last ESP32 timestamp rather than the phone clock.
  bool conducir(Estado direccion, uint32_t ronda, uint32_t id,
                uint32_t marca, uint32_t us) {
    actualizar(us);
    if (!esDireccion(direccion) || alarma() || !id || ronda != turno ||
        us - marca >= MAX_SIN_MANDO_US || (cerca && direccion != WALK_BACKWARD))
      return false;
    if (marcha()) {
      if (id != piloto || direccion != estado) return false;
    } else {
      cambiar(direccion, us);
      piloto = id;
    }
    // Renewing a command preserves the current gait phase.
    ultimo = us;
    return true;
  }

  // A release may arrive before the first movement packet. Cancel that
  // turn even when idle without interrupting an alarm or another driver.
  bool soltar(uint32_t ronda, uint32_t id, uint32_t us) {
    if (!id || ronda != turno || alarma() || (marcha() && id != piloto)) return false;
    cambiar(IDLE, us);
    return true;
  }

  // Echo width in microseconds. Zero means no valid return.
  void medir(uint32_t ancho, uint32_t us) {
    if (ancho >= 116 && ancho < 40 * 58) {
      if (!cerca) ordenar(ALERT_PHASE, us);
      cerca = true;
      libres = 0;
    } else if (cerca) {
      if (ancho == 0 || ancho >= 45 * 58) {
        if (++libres >= 3) cerca = false;
      } else {
        libres = 0;
      }
    }
  }

  // Unsigned subtraction handles micros() rollover.
  // Start each phase at the actual transition time, even after a delay.
  void actualizar(uint32_t us) {
    const uint32_t t = us - inicio;
    if (estado == ALERT_PHASE && t >= FASE_US) cambiar(WINDUP_PHASE, us);
    else if (estado == WINDUP_PHASE && t >= FASE_US) cambiar(ALARM_TRIGGERED, us);
    else if (estado == ALARM_TRIGGERED && t >= 2000000) cambiar(IDLE, us);
    else if (marcha()) {
      if (us - ultimo >= MAX_SIN_MANDO_US) cambiar(IDLE, us);
      else if (t >= CICLO_MS * 1000) inicio += CICLO_MS * 1000;
    }
  }
};
