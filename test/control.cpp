#include <assert.h>
#include "../src/control.h"

int main() {
  Control c;
  const uint32_t t = UINT32_MAX - 100000;  // Exercise micros() rollover.
  assert(!c.ordenar(WINDUP_PHASE, t));
  assert(!c.ordenar(ALARM_TRIGGERED, t));
  assert(!c.ordenar(WALK_FORWARD, t));
  assert(c.conducir(WALK_FORWARD, c.turno, 17, t, t));
  const uint32_t inicial = c.turno;
  c.medir(0, t);
  c.medir(40 * 58, t);
  assert(c.estado == WALK_FORWARD);
  c.medir(40 * 58 - 1, t);
  assert(c.estado == ALERT_PHASE);
  assert(!c.conducir(TURN_LEFT, c.turno, 18, t, t));
  assert(!c.soltar(inicial, 17, t));  // Releasing a button must not silence detection.
  c.actualizar(t + 499999);
  assert(c.estado == ALERT_PHASE);
  c.actualizar(t + 500000);
  assert(c.estado == WINDUP_PHASE);
  c.actualizar(t + 999999);
  assert(c.estado == WINDUP_PHASE);
  c.actualizar(t + 1000000);
  assert(c.estado == ALARM_TRIGGERED);
  c.actualizar(t + 3000000);
  c.medir(1200, t + 3000001);
  assert(c.estado == IDLE && c.cerca);
  assert(!c.conducir(WALK_FORWARD, c.turno, 17, 0, 0));
  assert(!c.conducir(TURN_RIGHT, c.turno, 17, 0, 0));
  assert(c.conducir(WALK_BACKWARD, c.turno, 18, 0, 0));
  assert(c.soltar(c.turno, 18, 1));

  // Rearm after three consecutive clear samples, with hysteresis.
  c.medir(3000, 1);
  c.medir(2400, 2);
  c.medir(0, 3);
  c.medir(0, 4);
  assert(c.cerca);
  c.medir(45 * 58, 5);
  assert(!c.cerca);
  assert(c.ordenar(ALERT_PHASE, 10));
  c.actualizar(1200010);
  assert(c.estado == WINDUP_PHASE);
  c.actualizar(1700009);
  assert(c.estado == WINDUP_PHASE);
  assert(c.ordenar(IDLE, 1700010));
  assert(c.estado == IDLE);

  Control izq, der, atras;
  assert(c.conducir(WALK_FORWARD, c.turno, 11, 0, 0));
  assert(izq.conducir(TURN_LEFT, izq.turno, 12, 0, 0));
  assert(der.conducir(TURN_RIGHT, der.turno, 13, 0, 0));
  assert(atras.conducir(WALK_BACKWARD, atras.turno, 14, 0, 0));
  for (uint32_t ms = 0; ms < CICLO_MS; ++ms) {
    int elevadas = 0;
    for (int i = 0; i < 4; ++i) {
      int x, z, xi, zi, xd, zd;
      c.paso(i, ms, x, z);
      izq.paso(i, ms, xi, zi);
      der.paso(i, ms, xd, zd);
      const int limite = i < 2 ? 14 : 6;
      assert(x >= -limite && x <= limite && z >= 0 && z <= 12);
      if (ms == 0 && i == 0) assert(x == -14);
      if (ms == 360 && i == 3) assert(x == -6);
      assert(zi == z && zd == z);
      assert(xi == (i%2 ? x : -x) && xd == -xi);
      int xa, za;
      atras.paso(i, ms, xa, za);
      assert(xa == -x && za == z);
      if (z > 0) ++elevadas;
    }
    assert(elevadas <= 1);
  }
  // Holding for longer than a full cycle must preserve the gait phase.
  for (uint32_t us = 100000; us <= 4000000; us += 100000) {
    assert(c.conducir(WALK_FORWARD, c.turno, 11, us-100000, us));
    assert(us - c.inicio == us % (CICLO_MS * 1000));
  }
  const uint32_t r = c.turno;
  assert(!c.conducir(TURN_LEFT, r, 11, 4000000, 4010000));
  assert(!c.conducir(WALK_FORWARD, r, 22, 4000000, 4020000));
  assert(!c.soltar(r, 22, 4030000));
  assert(c.soltar(r, 11, 4040000));
  assert(c.estado == IDLE && !c.conducir(WALK_FORWARD, r, 11, 4000000, 4050000));

  // Disconnection and delayed commands across micros() rollover.
  Control d;
  const uint32_t ronda = d.turno;
  assert(!d.conducir(WALK_FORWARD, ronda, 23, t-MAX_SIN_MANDO_US, t));
  assert(d.conducir(WALK_FORWARD, ronda, 23, t, t));
  d.actualizar(t + MAX_SIN_MANDO_US - 1);
  assert(d.marcha());
  d.actualizar(t + MAX_SIN_MANDO_US);
  assert(d.estado == IDLE && d.turno != ronda);
  assert(!d.conducir(WALK_FORWARD, ronda, 23, t+400000, t+460000));
  uint32_t ahora = d.turno;
  assert(d.soltar(ahora, 55, 600000));
  assert(!d.conducir(WALK_FORWARD, ahora, 55, 600000, 600001));
  assert(d.conducir(WALK_BACKWARD, d.turno, 66, 600000, 600100));
  assert(d.ordenar(IDLE, 600101) && !d.marcha());
}
