let CAM = { x: 11.0, z: 7.9, zoom: 25, angle: 0, targetX: 11.0, targetZ: 7.9, targetZoom: 25, targetAngle: 0 };
const KEYS = {}, HIT_BOXES = [];
let DRAG = null, ROTATING_SPEAKERS = [], LAST_SPEAKER_SWAP = 0, MINI_RECT = null;
const ROOM_HOTKEYS = ["all", "suites", "cowork", "ai-hub", "business", "purple-lab", "garden"];

function drawMiniMap(w, h, theme) {
  if (w < 380 || h < 220) { MINI_RECT = null; return; }
  const mw = 136, mh = 96, mx = w - mw - 12, my = 12, pad = 6;
  const ix = mx + pad, iy = my + pad, iw = mw - pad * 2, ih = mh - pad * 2;
  const sx = x => ix + (x / 22) * iw, sz = z => iy + (z / 16) * ih;
  MINI_RECT = { x: mx, y: my, w: mw, h: mh, ix, iy, iw, ih };
  ctx.save();
  roundRectPath(ctx, mx + 2, my + 2, mw, mh, 10);
  ctx.fillStyle = CURRENT_THEME === "night" ? "#000000" : "#3B2818"; ctx.fill();
  roundRectPath(ctx, mx, my, mw, mh, 10);
  ctx.fillStyle = theme.labelBg; ctx.fill();
  ctx.strokeStyle = CURRENT_THEME === "night" ? "#5C432C" : "#3B2818"; ctx.lineWidth = 1.4; ctx.stroke();
  [
    [0.4, 0.4, 8.4, 9.0, theme.woodFloor], [0.4, 9.5, 8.4, 3.0, theme.aiFloor],
    [0.4, 12.6, 8.4, 2.9, theme.bizFloor], [8.9, 0.4, 12.7, 3.8, theme.suiteFloor],
    [8.9, 4.2, 12.7, 5.2, theme.tileFloor], [9.0, 5.0, 3.4, 3.6, theme.grass],
    [8.9, 9.5, 12.7, 6.0, theme.labFloor]
  ].forEach(r => {
    ctx.fillStyle = r[4]; ctx.fillRect(sx(r[0]), sz(r[1]), (r[2] / 22) * iw, (r[3] / 16) * ih);
    ctx.strokeStyle = "rgba(59,40,24,0.28)"; ctx.lineWidth = 0.6; ctx.strokeRect(sx(r[0]), sz(r[1]), (r[2] / 22) * iw, (r[3] / 16) * ih);
  });
  Object.keys(AGENTS_RUNTIME).forEach(id => {
    const rt = AGENTS_RUNTIME[id];
    const active = rt.working || id === SELECTED_ID;
    ctx.fillStyle = id === SELECTED_ID ? "#3E7EC7" : (rt.working ? "#4A7C3A" : "rgba(59,40,24,0.45)");
    ctx.beginPath(); ctx.arc(sx(rt.curX), sz(rt.curZ), active ? 2.6 : 1.3, 0, Math.PI * 2); ctx.fill();
  });
  const vw = Math.max(14, Math.min(iw, (260 / Math.max(15, CAM.zoom)) * (iw / 22)));
  const vh = Math.max(10, Math.min(ih, (180 / Math.max(15, CAM.zoom)) * (ih / 16)));
  const cx = Math.max(ix + vw * 0.5, Math.min(ix + iw - vw * 0.5, sx(CAM.x)));
  const cy = Math.max(iy + vh * 0.5, Math.min(iy + ih - vh * 0.5, sz(CAM.z)));
  ctx.strokeStyle = "#EE921D"; ctx.lineWidth = 1.5; ctx.strokeRect(cx - vw * 0.5, cy - vh * 0.5, vw, vh);
  ctx.fillStyle = theme.labelFg; ctx.font = "800 8px ui-sans-serif, system-ui, sans-serif";
  ctx.textBaseline = "bottom"; ctx.fillText("RADAR", mx + 8, my + mh - 3);
  ctx.restore();
}

const canvas = document.getElementById("canvas");
const ctx = canvas.getContext("2d");
const stage = document.getElementById("stage");

function fitAllZoom() {
  const rect = stage && stage.getBoundingClientRect ? stage.getBoundingClientRect() : null;
  const w = (stage && stage.clientWidth) || (rect && rect.width) || 1200;
  const h = (stage && stage.clientHeight) || (rect && rect.height) || 700;
  return Math.max(15, Math.min(25, Math.floor(Math.min((w - 28) / 38, (h - 70) / 21))));
}

function resizeCanvas() {
  const r = stage.getBoundingClientRect(), dpr = Math.min(window.devicePixelRatio || 1, 2);
  canvas.width = Math.max(320, Math.floor(r.width * dpr));
  canvas.height = Math.max(460, Math.floor(r.height * dpr));
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
}

window.addEventListener("resize", resizeCanvas);
if (typeof ResizeObserver !== "undefined") new ResizeObserver(() => { resizeCanvas(); notifyHostSize(); }).observe(stage);
resizeCanvas();
CAM.zoom = CAM.targetZoom = fitAllZoom();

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
  if (e.target && (["INPUT", "TEXTAREA", "SELECT"].includes(e.target.tagName) || e.target.isContentEditable)) return;
  if (e.ctrlKey || e.metaKey || e.altKey) return;
  const k = e.key.toLowerCase();
  KEYS[k] = true;
  if (k === "q") rotateCam(-1);
  else if (k === "e") rotateCam(1);
  else if (k === "0") resetCamAngle();
  else if (k === "+" || k === "=") zoomCam(4);
  else if (k === "-") zoomCam(-4);
  else if (e.key === "Escape" && typeof closeArtifactPreview === "function") closeArtifactPreview();
  else if (k >= "1" && k <= "7") { focusRoom(ROOM_HOTKEYS[Number(k) - 1]); }
  else if (e.code === "Space" || k === " ") { e.preventDefault(); toggleFocusMode(); }
  else if (k === "f" && typeof toggleViewMode === "function") { toggleViewMode(); }
  else if (e.key === "/") {
    e.preventDefault();
    openInspector("staff");
    setTimeout(() => { const inp = document.getElementById("staff-search-input"); if (inp) { inp.focus(); inp.select(); } }, 20);
  }
});
window.addEventListener("keyup", e => { KEYS[e.key.toLowerCase()] = false; });

canvas.addEventListener("pointerdown", e => {
  const r = canvas.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
  if (MINI_RECT && x >= MINI_RECT.x && x <= MINI_RECT.x + MINI_RECT.w && y >= MINI_RECT.y && y <= MINI_RECT.y + MINI_RECT.h) {
    CAM.targetX = Math.max(0.5, Math.min(21.5, ((x - MINI_RECT.ix) / MINI_RECT.iw) * 22));
    CAM.targetZ = Math.max(0.5, Math.min(15.5, ((y - MINI_RECT.iy) / MINI_RECT.ih) * 16));
    if (typeof AUTO_FOLLOW !== "undefined" && AUTO_FOLLOW) { AUTO_FOLLOW = false; const bf = document.getElementById("btn-follow"); if (bf) bf.classList.remove("active"); }
    return;
  }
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
  const overMini = MINI_RECT && x >= MINI_RECT.x && x <= MINI_RECT.x + MINI_RECT.w && y >= MINI_RECT.y && y <= MINI_RECT.y + MINI_RECT.h;
  let found = null;
  for (let i = HIT_BOXES.length - 1; i >= 0; i--) {
    const b = HIT_BOXES[i];
    if (x >= b.x && x <= b.x + b.w && y >= b.y && y <= b.y + b.h) { found = b.id; break; }
  }
  HOVER_ID = found;
  stage.style.cursor = (found || overMini) ? "pointer" : "grab";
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
