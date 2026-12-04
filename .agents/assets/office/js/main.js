let CAM = { x: 11.0, z: 7.9, zoom: 25, angle: 0, targetX: 11.0, targetZ: 7.9, targetZoom: 25, targetAngle: 0 };
const KEYS = {}, HIT_BOXES = [];
let DRAG = null, ROTATING_SPEAKERS = [], LAST_SPEAKER_SWAP = 0;

const canvas = document.getElementById("canvas");
const ctx = canvas.getContext("2d");
const stage = document.getElementById("stage");

function resizeCanvas() {
  const r = stage.getBoundingClientRect(), dpr = Math.min(window.devicePixelRatio || 1, 2);
  canvas.width = Math.max(320, Math.floor(r.width * dpr));
  canvas.height = Math.max(460, Math.floor(r.height * dpr));
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
}

window.addEventListener("resize", resizeCanvas);
if (typeof ResizeObserver !== "undefined") new ResizeObserver(() => { resizeCanvas(); notifyHostSize(); }).observe(stage);
resizeCanvas();

let LAST_TICK = performance.now();
function loop(now) {
  const dt = Math.min(0.05, (now - LAST_TICK) / 1000);
  LAST_TICK = now;
  const panSpeed = dt * 8.5;
  let mx = 0, mz = 0;
  if (KEYS["w"] || KEYS["arrowup"]) { mx -= panSpeed * 0.7; mz -= panSpeed * 0.7; }
  if (KEYS["s"] || KEYS["arrowdown"]) { mx += panSpeed * 0.7; mz += panSpeed * 0.7; }
  if (KEYS["a"] || KEYS["arrowleft"]) { mx -= panSpeed * 0.7; mz += panSpeed * 0.7; }
  if (KEYS["d"] || KEYS["arrowright"]) { mx += panSpeed * 0.7; mz -= panSpeed * 0.7; }
  if (mx || mz) {
    const cosA = Math.cos(CAM.angle), sinA = Math.sin(CAM.angle);
    CAM.targetX += mx * cosA + mz * sinA;
    CAM.targetZ += -mx * sinA + mz * cosA;
  }
  const camLerp = Math.min(1, dt * 7);
  CAM.x += (CAM.targetX - CAM.x) * camLerp;
  CAM.z += (CAM.targetZ - CAM.z) * camLerp;
  CAM.zoom += (CAM.targetZoom - CAM.zoom) * camLerp;
  CAM.angle += ((CAM.targetAngle || 0) - CAM.angle) * camLerp;
  stepLife(now, dt);
  drawScene(now / 1000);
  requestAnimationFrame(loop);
}

window.addEventListener("keydown", e => {
  if (e.target && ["INPUT", "TEXTAREA"].includes(e.target.tagName)) return;
  const k = e.key.toLowerCase();
  KEYS[k] = true;
  if (k === "q") rotateCam(-1);
  if (k === "e") rotateCam(1);
});
window.addEventListener("keyup", e => { KEYS[e.key.toLowerCase()] = false; });

canvas.addEventListener("pointerdown", e => {
  const r = canvas.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
  for (let i = HIT_BOXES.length - 1; i >= 0; i--) {
    const b = HIT_BOXES[i];
    if (x >= b.x && x <= b.x + b.w && y >= b.y && y <= b.y + b.h) { selectAgent(b.id); return; }
  }
  DRAG = { sx: e.clientX, sy: e.clientY, cx: CAM.targetX, cz: CAM.targetZ };
  if (typeof AUTO_FOLLOW !== "undefined" && AUTO_FOLLOW) {
    AUTO_FOLLOW = false;
    const bf = document.getElementById("btn-follow");
    if (bf) bf.classList.remove("active");
  }
});

window.addEventListener("pointermove", e => {
  const r = canvas.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
  if (DRAG) {
    const dx = (e.clientX - DRAG.sx) / (CAM.zoom * 1.5), dy = (e.clientY - DRAG.sy) / (CAM.zoom * 0.9);
    const cosA = Math.cos(CAM.angle), sinA = Math.sin(CAM.angle);
    CAM.targetX = DRAG.cx + (-(dx + dy) * 0.5) * cosA + ((dx - dy) * 0.5) * sinA;
    CAM.targetZ = DRAG.cz - (-(dx + dy) * 0.5) * sinA + ((dx - dy) * 0.5) * cosA;
    return;
  }
  let found = null;
  for (let i = HIT_BOXES.length - 1; i >= 0; i--) {
    const b = HIT_BOXES[i];
    if (x >= b.x && x <= b.x + b.w && y >= b.y && y <= b.y + b.h) { found = b.id; break; }
  }
  HOVER_ID = found;
  stage.style.cursor = found ? "pointer" : "grab";
});

window.addEventListener("pointerup", () => { DRAG = null; });
canvas.addEventListener("wheel", e => {
  e.preventDefault();
  CAM.targetZoom = Math.max(15, Math.min(48, CAM.targetZoom - e.deltaY * 0.025));
}, { passive: false });

const _insEl = document.getElementById("inspector");
const _btnIns = document.getElementById("btn-inspector");
if (_insEl) _insEl.classList.toggle("hidden", !INSPECTOR_OPEN);
if (_btnIns) _btnIns.classList.toggle("active", INSPECTOR_OPEN);
syncRuntimeAgents();
updateTopHud();
renderLiveBanner();
renderDrawer();
notifyHostSize();
requestAnimationFrame(loop);
if (typeof initMcpBridge === "function") initMcpBridge();
if (typeof pollLiveStateNow === "function") setInterval(pollLiveStateNow, 1500);
