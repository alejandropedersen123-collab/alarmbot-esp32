#pragma once
#include <Arduino.h>
#include <WiFi.h>
#include <Preferences.h>
#include <esp_http_server.h>
#include "control.h"

// The HTTP server runs in its own task. Keep locked sections short.
struct Panel {
  Control control;
  int mm = -1;
  int motores = 0;  // 0 centering, 1 ready, -1 bus error
};
Panel panel;
portMUX_TYPE cerrojo = portMUX_INITIALIZER_UNLOCKED;

const char PAGINA[] PROGMEM = R"HTML(<!doctype html>
<html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Alarmbot · Remote</title>
<style>
*{box-sizing:border-box}
:root{--ink:#34312b;--green:#68b282;--sun:#fadc31;--violet:#4a3e78}
body{margin:0;background:#252421;color:var(--ink);font:16px "Trebuchet MS",system-ui,sans-serif}
main{width:min(100%,440px);margin:3vh auto;padding:20px;background:var(--sun);border-radius:34px;
box-shadow:inset 0 -7px #d9b928}
header,section{display:flex;align-items:center;justify-content:space-between}
h1{font:italic 900 32px "Franklin Gothic Heavy",sans-serif;letter-spacing:-1px;margin:0}
#link{font-weight:bold;font-size:14px;display:flex;align-items:center;gap:6px}
#link:before{content:"";width:10px;height:10px;border-radius:50%;background:#a53e39}
#link.on:before{background:#297548}
section{margin-top:13px;background:var(--ink);color:#fff;padding:19px;border-radius:13px 13px 32px 32px}
small{display:block;color:#ddd9ca;margin-bottom:4px}
strong{font-size:clamp(21px,6.6vw,29px);font-variant-numeric:tabular-nums}
output{color:#93eab0;font-weight:bold;text-align:right;font-size:18px}
p{min-height:2.6em;margin:14px 0 6px;line-height:1.28}
nav{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;
touch-action:none;user-select:none;-webkit-user-select:none;-webkit-touch-callout:none}
button{color:inherit;cursor:pointer;background:#fffbea;border:none;border-radius:18px;
font:inherit;font-weight:bold;touch-action:none;box-shadow:inset 0 -4px 0 #0002}
nav button{min-height:clamp(70px,12vh,94px);padding:6px 1px 9px;font-size:clamp(13px,4vw,16px)}
button:focus-visible{outline:3px solid #175298;outline-offset:2px}
button:disabled{opacity:.52}
button.held{background:var(--green);color:#11251c;box-shadow:inset 0 0 0 3px #264d36}
button:active{transform:translateY(2px)}
svg{width:30px;height:30px;display:block;margin:auto auto 3px;fill:none;stroke:currentColor;
stroke-linecap:round;stroke-linejoin:round;stroke-width:2.4;pointer-events:none}
#up{grid-column:2}#left{grid-column:1}#back{grid-column:2}
#stop{background:var(--ink);color:#fff}#stop svg{fill:#ff8669;stroke:none}
#test{display:block;width:100%;margin:16px 0 4px;background:var(--violet);color:white;
padding:14px;border-bottom:4px solid #e188fc}
@media(max-width:440px),(max-height:680px){main{margin:0 auto;border-radius:0 0 26px 26px;padding:14px}}
@media(max-height:500px) and (min-width:560px){
main{display:grid;width:min(100%,810px);grid-template-columns:1fr 1.1fr;gap:0 18px}
nav{grid-column:2;grid-row:1/5}nav button{min-height:70px}section{padding:10px}p{font-size:14px}
#test{margin-top:4px}h1{font-size:25px}strong{font-size:20px}output{font-size:15px}}
</style>
<main><header><h1>Alarmbot</h1><span id="link">Connecting</span></header>
<section><div><small>Front distance</small><strong id="range">—</strong></div>
<output id="state">Waiting</output></section>
<p id="info" role="status">Connect your phone to Alarmbot-AP.</p>
<nav aria-label="Drive controls">
<button id="up" data-dir="1" disabled><svg viewBox="0 0 24 24"><path d="M12 21V3m-8 8 8-8 8 8"/></svg>Forward</button>
<button id="left" data-dir="2" disabled><svg viewBox="0 0 24 24"><path d="M21 19v-4q0-6-6-6H3m6-6L3 9l6 6"/></svg>Left</button>
<button id="stop" aria-label="Stop and mute"><svg viewBox="0 0 24 24"><rect x="4" y="4" width="16" height="16" rx="3"/></svg>Stop</button>
<button id="right" data-dir="3" disabled><svg viewBox="0 0 24 24"><path d="M3 19v-4q0-6 6-6h12m-6-6 6 6-6 6"/></svg>Right</button>
<button id="back" data-dir="7" disabled><svg viewBox="0 0 24 24"><path d="M12 3v18m-8-8 8 8 8-8"/></svg>Reverse</button>
</nav>
<button id="test" disabled>Test alarm</button>
</main>
<script>
const el=id=>document.getElementById(id), dirs=document.querySelectorAll('[data-dir]');
const names=['Idle','Moving forward','Turning left','Turning right','Alert','Windup','Alarm','Reversing'];
const keys={ArrowUp:'up',ArrowLeft:'left',ArrowRight:'right',ArrowDown:'back',
            KeyW:'up',KeyA:'left',KeyD:'right',KeyS:'back'};
let dato=null, activa=null, revision=0, reloj;
function pintar(){
  const d=dato, alarma=d && d.e>=4 && d.e<=6;
  el('link').textContent=d?'Online':'Offline';
  el('link').classList.toggle('on',!!d);
  el('range').textContent=!d?'—':d.mm<0?'No echo':(d.mm/10).toFixed(1)+' cm';
  el('state').textContent=d?names[d.e]:'Waiting';
  el('info').textContent=!d?'Check your connection to Alarmbot-AP. Press again when online.':
    d.ok<0?'Switch off servo power and check the PCA9685.':
    !d.ok?'Centering the legs…':alarma?'Movement paused. Press Stop to mute the alarm.':
    d.e===7?'Check behind the robot. There is no rear sensor.':
    d.cerca?'Obstacle ahead. If the path behind is clear, hold Reverse.':
    activa?'Release to stop. The front sensor is active.':
    d.e?'Another controller is driving. You can still press Stop.':
    'Hold a direction to move. Release to stop.';
  for(const b of dirs){
    const propia=activa && activa.b===b;
    b.classList.toggle('held',!!propia);
    b.disabled=!propia && (!d || d.ok!==1 || !!activa || d.e!==0 || (d.cerca && b.id!=='back'));
  }
  el('test').disabled=!d || !!activa || alarma || !!d.e;
}
function datosPulsacion(a){return '&r='+a.r+'&i='+a.i}
function latido(){
  if(activa) enviar(activa.b.dataset.dir+datosPulsacion(activa)+'&t='+dato.t);
  else enviar();
}
// An old response must never reactivate a canceled command.
async function enviar(orden){
  clearTimeout(reloj);
  const actual=++revision, post=orden!==undefined;
  const abortar=new AbortController(), limite=setTimeout(()=>abortar.abort(),post?330:850);
  try{
    const r=await fetch(post?'/orden?c='+orden:'/estado',{
      method:post?'POST':'GET',headers:{'X-Mando':'1'},signal:abortar.signal,
      cache:'no-store',keepalive:post && (orden==='0'||orden.startsWith('8&'))});
    if(!r.ok && r.status!==409) throw Error();
    const d=await r.json();
    if(actual!==revision) return;
    if(!r.ok || (activa && (d.e!==Number(activa.b.dataset.dir) || d.r!==activa.r))) activa=null;
    dato=d;
  }catch{
    if(actual!==revision) return;
    dato=null;
    activa=null;
  }finally{clearTimeout(limite)}
  pintar();
  reloj=setTimeout(latido,activa?105:180);
}
function iniciar(b,origen){
  if(activa || !dato || b.disabled || document.hidden) return;
  const i=crypto.getRandomValues(new Uint32Array(1))[0] || 1;
  activa={b,origen,i,r:dato.r};
  pintar();
  latido();
}
function finalizar(orden){
  if(!orden && !activa) return;
  const c=orden || '8'+datosPulsacion(activa);
  activa=null;
  for(const b of dirs){ b.classList.remove('held'); b.disabled=true }
  el('test').disabled=true;
  enviar(c);
}
for(const b of dirs){
  b.onpointerdown=e=>{
    if(!e.isPrimary || e.button!==0 || activa) return;
    e.preventDefault();
    b.setPointerCapture(e.pointerId);
    iniciar(b,e.pointerId);
  };
  b.onpointermove=e=>{
    if(activa && activa.origen===e.pointerId){
      const r=b.getBoundingClientRect();
      if(e.clientX<r.left || e.clientX>r.right || e.clientY<r.top || e.clientY>r.bottom) finalizar();
    }
  };
  b.onlostpointercapture=e=>{if(activa && activa.origen===e.pointerId) finalizar()};
  b.oncontextmenu=e=>e.preventDefault();
}
for(const evento of ['pointerup','pointercancel']){
  window.addEventListener(evento,e=>{if(activa && activa.origen===e.pointerId) finalizar()});
}
window.addEventListener('keydown',e=>{
  if(e.altKey || e.ctrlKey || e.metaKey) return;
  if(e.code==='Space' || e.code==='Escape'){
    e.preventDefault(); if(!e.repeat) finalizar('0'); return;
  }
  const b=keys[e.code]?el(keys[e.code]):e.code==='Enter' && e.target.closest('[data-dir]');
  if(b){e.preventDefault();if(!e.repeat) iniciar(b,e.code)}
});
window.addEventListener('keyup',e=>{if(activa && activa.origen===e.code) finalizar()});
window.addEventListener('blur',()=>finalizar());
window.addEventListener('pagehide',()=>finalizar());
document.addEventListener('visibilitychange',()=>{if(document.hidden) finalizar()});
el('stop').onclick=()=>finalizar('0');
el('test').onclick=()=>finalizar('4');
enviar();
</script></html>)HTML";

esp_err_t pagina(httpd_req_t *r) {
  httpd_resp_set_type(r, "text/html; charset=utf-8");
  httpd_resp_set_hdr(r, "X-Frame-Options", "DENY");
  httpd_resp_set_hdr(r, "Cache-Control", "no-store");
  return httpd_resp_sendstr(r, PAGINA);
}

// Accept only decimal integers that fit in a uint32_t.
bool parametro(const char *query, const char *clave, uint32_t &valor) {
  char s[11] = {};
  if (httpd_query_key_value(query, clave, s, sizeof s) != ESP_OK || !s[0]) return false;
  valor = 0;
  for (const char *p = s; *p; ++p) {
    if (*p < '0' || *p > '9') return false;
    uint32_t digito = *p - '0';
    if (valor > (UINT32_MAX - digito) / 10) return false;
    valor = valor * 10 + digito;
  }
  return true;
}

esp_err_t atender(httpd_req_t *r) {
  char q[64] = {};
  uint32_t c = 0, ronda = 0, id = 0, marca = 0;
  bool orden = r->method == HTTP_POST;
  if (orden && (!httpd_req_get_hdr_value_len(r, "X-Mando") || r->content_len ||
      httpd_req_get_url_query_str(r, q, sizeof q) != ESP_OK ||
      !parametro(q, "c", c) || c > 8 || c == 5 || c == 6 ||
      ((c != 0 && c != 4) && (!parametro(q, "r", ronda) ||
       !parametro(q, "i", id) || !id || (c != 8 && !parametro(q, "t", marca)))))) {
    return httpd_resp_send_err(r, HTTPD_400_BAD_REQUEST, "Invalid command");
  }
  bool admitida = true;
  portENTER_CRITICAL(&cerrojo);
  uint32_t us = micros();
  if (orden) {
    if (c == 8) admitida = panel.control.soltar(ronda, id, us);
    else if (c == 0 || c == 4) admitida = panel.control.ordenar(static_cast<Estado>(c), us);
    else admitida = panel.motores == 1 &&
      panel.control.conducir(static_cast<Estado>(c), ronda, id, marca, us);
  }
  Panel foto = panel;
  portEXIT_CRITICAL(&cerrojo);

  char json[112];
  snprintf(json, sizeof json, "{\"e\":%u,\"mm\":%d,\"ok\":%d,\"cerca\":%d,\"r\":%u,\"t\":%u}",
           unsigned(foto.control.estado), foto.mm, foto.motores, foto.control.cerca,
           unsigned(foto.control.turno), unsigned(us));
  if (!admitida) httpd_resp_set_status(r, "409 Conflict");
  httpd_resp_set_type(r, "application/json");
  httpd_resp_set_hdr(r, "Cache-Control", "no-store");
  return httpd_resp_sendstr(r, json);
}

bool iniciarPortal() {
  if (!WiFi.mode(WIFI_AP)) return false;
  Preferences memoria;
  if (!memoria.begin("alarmbot", false)) return false;
  String clave = memoria.getString("clave", "");
  if (!clave.length()) {
    char nueva[17];
    snprintf(nueva, sizeof nueva, "%08lx%08lx", (unsigned long)esp_random(),
             (unsigned long)esp_random());
    clave = nueva;
    if (!memoria.putString("clave", clave)) return false;
  }
  memoria.end();
  if (!WiFi.softAP("Alarmbot-AP", clave.c_str())) return false;
  httpd_config_t config = HTTPD_DEFAULT_CONFIG();
  config.lru_purge_enable = true;
  httpd_handle_t servidor = nullptr;
  if (httpd_start(&servidor, &config) != ESP_OK) return false;
  const httpd_uri_t rutas[] = {
    {"/", HTTP_GET, pagina, nullptr},
    {"/estado", HTTP_GET, atender, nullptr},
    {"/orden", HTTP_POST, atender, nullptr}
  };
  for (const auto &ruta : rutas) {
    if (httpd_register_uri_handler(servidor, &ruta) != ESP_OK) return false;
  }
  Serial.printf("Alarmbot-AP | password %s | http://%s/\n", clave.c_str(),
                WiFi.softAPIP().toString().c_str());
  return true;
}
