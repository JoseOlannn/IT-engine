function setTheme(name) {
  if (!THEMES[name]) return;
  CURRENT_THEME = name;
  document.body.classList.remove("theme-day", "theme-sunset", "theme-night");
  document.body.classList.add("theme-" + name);
  const b = document.getElementById("btn-theme");
  if (b) b.textContent = ({ day: "Dia", sunset: "Tarde", night: "Noche" })[name] || "Dia";
}
function cycleTheme() { const o = ["day", "sunset", "night"]; setTheme(o[(o.indexOf(CURRENT_THEME) + 1) % 3]); }
function toggleFocusMode() {
  FOCUS_MODE = !FOCUS_MODE;
  const b = document.getElementById("btn-focus");
  if (b) { b.classList.toggle("active", FOCUS_MODE); b.setAttribute("aria-pressed", String(FOCUS_MODE)); b.textContent = FOCUS_MODE ? "Enfoque" : "Todos (56)"; }
}
function toggleAutoFollow() {
  AUTO_FOLLOW = !AUTO_FOLLOW;
  const b = document.getElementById("btn-follow");
  if (b) { b.classList.toggle("active", AUTO_FOLLOW); b.setAttribute("aria-pressed", String(AUTO_FOLLOW)); }
  if (AUTO_FOLLOW) LAST_AUTO_ROOM = "";
}
function rotateCam(dir) { CAM.targetAngle = (CAM.targetAngle || 0) + dir * (Math.PI / 4); }
function resetCamAngle() { CAM.targetAngle = 0; }
function zoomCam(delta) { CAM.targetZoom = Math.max(15, Math.min(48, CAM.targetZoom + delta)); }
function focusRoom(roomKey) {
  ACTIVE_ROOM = roomKey || "all";
  if (typeof CAM === "undefined") return;
  const v = ROOM_VIEWS[ACTIVE_ROOM] || ROOM_VIEWS.all;
  CAM.targetX = v.x; CAM.targetZ = v.z; CAM.targetZoom = (ACTIVE_ROOM === "all" && typeof fitAllZoom === "function") ? fitAllZoom() : v.zoom;
  document.querySelectorAll(".room-pill").forEach(btn => { const isAct = btn.getAttribute("data-room") === ACTIVE_ROOM; btn.classList.toggle("active", isAct); btn.setAttribute("aria-selected", String(isAct)); });
}
function toggleInspector() { INSPECTOR_OPEN = !INSPECTOR_OPEN; document.getElementById("inspector").classList.toggle("hidden", !INSPECTOR_OPEN); const b = document.getElementById("btn-inspector"); if (b) { b.classList.toggle("active", INSPECTOR_OPEN); b.setAttribute("aria-pressed", String(INSPECTOR_OPEN)); } resizeCanvas(); }
function openInspector(tabName) { INSPECTOR_OPEN = true; document.getElementById("inspector").classList.remove("hidden"); const b = document.getElementById("btn-inspector"); if (b) { b.classList.add("active"); b.setAttribute("aria-pressed", "true"); } if (tabName) setTab(tabName); resizeCanvas(); }
function setTab(tabName) {
  ACTIVE_TAB = tabName;
  document.querySelectorAll(".ins-tab").forEach(btn => btn.classList.toggle("active", btn.getAttribute("data-tab") === tabName));
  renderDrawer();
}

function previewFeedItem(idx) {
  const item = (STATE.activity_feed || [])[idx];
  if (!item) return;
  const id = item.agent || "orquestador";
  SELECTED_ID = id;
  if (typeof VIEW_MODE !== "undefined" && VIEW_MODE === "flow" && typeof toggleViewMode === "function") toggleViewMode();
  const rt = AGENTS_RUNTIME[id], seat = SEAT_SPOTS[id];
  if (rt || seat) { CAM.targetX = rt ? rt.curX : seat.x; CAM.targetZ = rt ? rt.curZ : seat.z; CAM.targetZoom = Math.max(CAM.targetZoom, 32); }
  if (rt) { rt.bubbleText = item.summary || rt.bubbleText; rt.hot = true; }
  renderDrawer();
}
function selectAgent(id) {
  SELECTED_ID = id;
  const rt = AGENTS_RUNTIME[id], seat = SEAT_SPOTS[id];
  if (rt || seat) { CAM.targetX = rt ? rt.curX : seat.x; CAM.targetZ = rt ? rt.curZ : seat.z; }
  openInspector("staff");
}
function filterPhase(pNum) { PHASE_FILTER = PHASE_FILTER === pNum ? 0 : pNum; openInspector("staff"); }

function renderLiveBanner() {
  const stepEl = document.getElementById("live-step-line");
  const subEl = document.getElementById("ticker-text");
  const dotEl = document.getElementById("live-dot");
  const modEl = document.getElementById("live-model-pill");
  const live = STATE.live || {};
  const fresh = _isLiveFresh();
  const recent = !fresh && typeof _isLiveRecent === "function" && _isLiveRecent();
  const latest = (STATE.activity_feed || [])[0];

  if (dotEl) dotEl.classList.toggle("idle", !fresh && !recent);
  if (stepEl) {
    const activeStep = (live.steps || []).find(st => st.status === "in_progress");
    const toolAct = (live.active_tool && live.active_tool !== "prompt" && live.active_tool !== "update_steps") ? live.active_summary : "";
    const stepTxt = toolAct || live.current_focus || (activeStep ? activeStep.title : "") || live.active_summary;
    const wsTag = STATE.workspace_name ? ("[" + STATE.workspace_name + "] ") : "";
    stepEl.textContent = fresh && stepTxt ? (wsTag + stepTxt) : (recent ? (wsTag + "Ultimo (" + (live.stale_seconds || 0) + "s): " + (live.last_summary || "Turno completado")) : (latest ? (wsTag + latest.summary) : (wsTag + "Equipo en espera autonoma")));
  }
  if (subEl) {
    const caller = live.caller, callee = live.callee || live.active_agent;
    if (fresh && caller && callee && caller !== callee) subEl.textContent = caller + " consultando a " + callee + " · " + (live.active_tool || "en curso");
    else if (fresh && callee) subEl.textContent = callee + " ejecutando " + (live.active_tool || "tarea real");
    else if (recent) subEl.textContent = (live.last_agent || "orquestador") + " · " + (live.last_model || "Gemini 4");
    else subEl.textContent = (STATE.project?.display_name || "Workspace activo") + " · Vida autonoma";
  }
  if (modEl) {
    const mc = MODEL_COLORS[live.model_name] || {};
    modEl.textContent = (mc.short || live.model_name || "Carbon") + " · " + (live.effort_es || "Alto");
  }
}

function updateTopHud() {
  const proj = STATE.project || {}, pNum = Number(proj.phase || 1) || 1;
  const meta = (STATE.phases || DEFAULT_PHASES).find(p => Number(p.num) === pNum) || DEFAULT_PHASES[0];
  const projEl = document.getElementById("hud-project"), phaseEl = document.getElementById("hud-phase");
  const modEl = document.getElementById("hud-model"), liveEl = document.getElementById("hud-live");
  const live = STATE.live || {};
  if (projEl) projEl.textContent = (proj.is_protocol_active && STATE.workspace_name && proj.display_name && !proj.display_name.includes(STATE.workspace_name)) ? (STATE.workspace_name + " · " + proj.display_name) : (proj.display_name || STATE.workspace_name || "Workspace activo");
  if (phaseEl) phaseEl.textContent = proj.is_protocol_active ? ("Fase " + pNum + " / " + meta.gate) : "Tarea Rapida";
  if (modEl) modEl.textContent = ((MODEL_COLORS[live.model_name] || {}).short || live.model_name || "Carbon") + " · " + (live.effort_es || "Alto");
  const skEl = document.getElementById("ins-skills");
  if (skEl && STATE.metrics && STATE.metrics.skills_count) skEl.textContent = String(STATE.metrics.skills_count);
  if (liveEl) {
    const hhmmss = LAST_LIVE_SYNC_MS ? new Date(LAST_LIVE_SYNC_MS).toTimeString().slice(0, 8) : "";
    const wsBase = STATE.workspace_name || (STATE.workspace ? String(STATE.workspace).split(/[\\/]/).pop() : "workspace");
    const lbl = TRANSPORT_MODE === "mcp" ? ("EN VIVO MCP " + hhmmss) : (TRANSPORT_MODE === "http" ? ("EN VIVO HTTP " + hhmmss) : "Snapshot estatico · abre IT Engine Office o --serve");
    liveEl.innerHTML = '<i class="dot-live"></i>' + escHtml(lbl.trim());
    liveEl.title = "Workspace: " + wsBase + " · Clic para sincronizar ahora";
  }
  const phDiv = document.getElementById("hud-phases");
  if (phDiv) {
    const gates = proj.gates || {};
    phDiv.innerHTML = (STATE.phases || DEFAULT_PHASES).map(p => {
      const gSt = String(gates[p.gate] || "pending").toLowerCase();
      const cur = proj.is_protocol_active && Number(p.num) === pNum;
      const cls = gSt === "passed" ? "passed" : (cur ? "current" : "");
      return '<span class="phase-pill ' + cls + '" onclick="filterPhase(' + p.num + ')" title="' + p.name + ' (' + p.artifact + ' · ' + gSt + ')">' + p.gate + '</span>';
    }).join("");
  }
}

function renderDrawer() {
  const body = document.getElementById("ins-body");
  if (!body) return;
  const proj = STATE.project || {}, m = STATE.metrics || {}, fin = STATE.finops || {}, live = STATE.live || {};

  if (ACTIVE_TAB === "overview") {
    const tasksDone = (STATE.tasks || []).filter(t => t.status === "done" || t.done).length, tasksTotal = (STATE.tasks || []).length;
    const stepsHtml = (live.steps || []).map(st => {
      const tag = st.status === "done" ? "[OK]" : (st.status === "in_progress" ? "[>>]" : "[ ]");
      return '<div class="step-row ' + escHtml(st.status) + '"><span class="step-tag">' + tag + '</span><span>' + escHtml(st.title) + '</span></div>';
    }).join("");
    body.innerHTML = `
      <div class="card">
        <div class="card-title">Proyecto y Workspace</div>
        <div style="font-weight:700;font-size:13px;margin-bottom:3px;">${escHtml(proj.display_name || "Workspace activo")}</div>
        <div style="font-size:11px;color:#6F5A45;">${proj.is_protocol_active ? ("Fase " + (proj.phase || 1) + "/7 · " + escHtml(proj.phase_status || "in_progress")) : "Modo Tarea Rapida"} ${proj.branch ? ("· Rama <code>" + escHtml(proj.branch) + "</code>") : ""}</div>
        ${typeof renderWorkspaceSwitcherHtml === "function" ? renderWorkspaceSwitcherHtml() : ""}
        ${typeof renderProjectSwitcherHtml === "function" ? renderProjectSwitcherHtml(proj) : ""}
        ${proj.next ? '<div style="margin-top:6px;font-size:11px;padding-top:6px;border-top:1px solid #EFE9DC;"><b>Siguiente:</b> ' + escHtml(proj.next) + '</div>' : ''}
      </div>
      <div class="card card-live">
        <div class="card-title" style="color:#4A7C3A;">Ejecucion y Esfuerzo en Vivo</div>
        <div style="font-size:11px;margin-bottom:4px;"><b>Agente:</b> ${escHtml(_isLiveFresh() ? (live.active_agent || "orquestador") : ((typeof _isLiveRecent === "function" && _isLiveRecent() && live.last_agent) ? (live.last_agent + " (hace " + (live.stale_seconds || 0) + "s)") : (live.active_agent || "orquestador")))} ${live.caller && live.callee && live.caller !== live.callee ? ('(' + escHtml(live.caller) + ' -> ' + escHtml(live.callee) + ')') : ''}</div>
        <div style="margin-bottom:5px;"><span class="chip chip-model">${escHtml(live.model_name || "Gemini 4 Carbon")} · Esfuerzo ${escHtml(live.effort_es || "Alto")}</span></div>
        <div style="font-size:11px;margin-bottom:4px;">${escHtml((_isLiveFresh() ? (live.active_summary || live.current_focus) : ((typeof _isLiveRecent === "function" && _isLiveRecent() && live.last_summary) ? live.last_summary : (live.active_summary || live.current_focus))) || "Equipo en espera autonoma")}</div>
        ${stepsHtml || '<div style="font-size:10px;color:#6F5A45;">Los pasos en vivo se muestran aqui al ejecutarse.</div>'}
      </div>
      <div class="card">
        <div class="card-title">Salud, Modelos y Artefactos</div>
        <div style="font-size:11px;margin-bottom:5px;">Hooks: <b>${STATE.health?.hooks_alive ? "ACTIVO" : "EN ESPERA"}</b>${STATE.health?.stale_seconds != null ? (" (" + STATE.health.stale_seconds + "s)") : ""} · Subagentes reales: <b>${STATE.health?.real_subagent_runs || 0}</b></div>
        <div style="font-size:10px;color:#6F5A45;margin-bottom:5px;">Rutas T0/T1f/T1/T2/T3: <b>${(STATE.health?.route_counts?.T0 || 0)}/${(STATE.health?.route_counts?.T1_fast || 0)}/${(STATE.health?.route_counts?.T1 || 0)}/${(STATE.health?.route_counts?.T2 || 0)}/${(STATE.health?.route_counts?.T3 || 0)}</b></div>
        <div style="font-size:11px;margin-bottom:6px;">Skills: <b>${m.skills_count || 59}</b> · Roles: <b>${m.roles_count || 38}</b> · Agentes: <b>${m.subagents_count || 17}</b> · Tareas: <b>${tasksDone}/${tasksTotal}</b> · Guardrails: <b>${m.policy_total || 124}</b></div>
        ${(STATE.artifacts || []).map(a => '<div style="display:flex;justify-content:space-between;padding:2px 0;font-size:11px;border-top:1px solid #EFE9DC;' + (a.exists ? 'cursor:pointer;' : '') + '"' + (a.exists ? (' onclick="previewOfficeArtifact(\'' + escHtml(a.name) + '\')" title="Clic para leer artefacto"') : '') + '><span>' + escHtml(a.name) + '</span><span>' + (a.exists ? 'Leer' : '--') + '</span></div>').join("")}
        <div id="artifact-preview-out">${(typeof _UI_CACHE !== "undefined" && _UI_CACHE.artifactHtml) || ""}</div>
        <div class="action-row"><button class="tb-btn" onclick="runOfficeGateCheck()">Verificar G1-G7</button><button class="tb-btn" onclick="runOfficeDoctor()">Ejecutar Doctor</button><button class="tb-btn" onclick="previewOfficeArtifact('PROGRESS.md')">PROGRESS</button></div>
        <div id="gate-check-out" style="margin-top:5px;display:flex;flex-wrap:wrap;gap:4px;font-size:10px;">${(typeof _UI_CACHE !== "undefined" && _UI_CACHE.gatesHtml) || ""}</div>
        <div id="doctor-check-out" style="margin-top:4px;font-size:10px;">${(typeof _UI_CACHE !== "undefined" && _UI_CACHE.doctorHtml) || ""}</div>
        <div style="margin-top:6px;padding-top:6px;border-top:1px solid #D6CCB8;font-size:10px;color:#6F5A45;display:flex;gap:8px;flex-wrap:wrap;"><span><i class="leg-dot" style="background:#4A7C3A;"></i>Activo</span><span><i class="leg-dot" style="background:#3E7EC7;"></i>Handoff</span><span><i class="leg-dot" style="background:#B4690E;"></i>Pausa</span><span>Teclas: 1-7 · Espacio · F · /</span></div>
      </div>${typeof renderUniversalEcosystemHtml === "function" ? renderUniversalEcosystemHtml() : ""}${typeof renderCompanySquadsHtml === "function" ? renderCompanySquadsHtml() : ""}`;
    return;
  }

  if (ACTIVE_TAB === "activity") {
    const feed = (STATE.activity_feed || []).slice(0, 20);
    body.innerHTML = `<div class="card"><div class="card-title">Linea de Tiempo Real (${feed.length})</div>` +
      feed.map((f, idx) => {
        const st = STATE.staff.find(x => x.id === f.agent);
        return `<div class="feed-item" style="cursor:pointer;" onclick="previewFeedItem(${idx})">
          <div class="feed-meta"><b>${escHtml(st ? st.name : f.agent)}</b><span>${escHtml(f.model || f.source || f.kind)} · ${escHtml((f.ts || "").slice(11, 19))}</span></div>
          <div>${escHtml(f.summary)}</div>
        </div>`;
      }).join("") + `</div>`;
    return;
  }

  if (ACTIVE_TAB === "finops") { body.innerHTML = typeof renderFinopsTab === "function" ? renderFinopsTab(fin, STATE.health || {}) : ""; return; }
  if (ACTIVE_TAB === "guardrail") {
    const rules = (STATE.policy_rules || []).slice(0, 18), tester = typeof renderGuardTesterHtml === "function" ? renderGuardTesterHtml() : "";
    body.innerHTML = tester + `<div class="card"><div class="card-title">Seguridad y Guardrails (${m.policy_total || 124})</div><div style="font-size:11px;">Bloqueos: <b>${m.guard_blocks || 0}</b> · Confirmaciones: <b>${m.guard_asks || 0}</b> · Sin verificar: <b>${m.unverified ? "Si" : "No"}</b></div></div><div class="card"><div class="card-title">Reglas Activas</div>` +
      rules.map(r => '<div style="font-size:11px;padding:4px 0;border-top:1px solid #EFE9DC;"><span class="chip">' + escHtml(r.action || r.d) + '</span> <span style="font-size:10px;color:#6F5A45;">' + escHtml(r.r || "") + '</span><div><code>' + escHtml(r.pattern || r.p) + '</code></div></div>').join("") + `</div>`;
    return;
  }

  const selected = STATE.staff.find(s => s.id === SELECTED_ID) || STATE.staff[0];
  const selRt = selected && AGENTS_RUNTIME[selected.id];
  const selEff = (selRt && selRt.working && selRt.liveEffort) || (selected && (selected.last_effort || selected.effort)) || "Medio";
  const hist = (selected && selected.recent_actions) ? selected.recent_actions : [];
  body.innerHTML = `${selected ? `<div class="card card-live"><div style="display:flex;justify-content:space-between;align-items:center;"><b style="font-size:13px;">${escHtml(selected.name)}</b><span class="chip chip-model">${escHtml(selected.last_model || selected.model)} · ${escHtml(selEff)}</span></div><div style="font-size:11px;color:#6F5A45;margin:5px 0;">${escHtml(selected.duty)}</div><div style="font-size:10px;font-weight:700;color:#4A7C3A;margin-top:6px;">ACTIVIDAD REAL (${selected.dispatches || 0})</div>${hist.length ? hist.map(h => '<div style="font-size:11px;margin-top:3px;">- ' + escHtml(h.summary) + '</div>').join("") : '<div style="font-size:11px;color:#6F5A45;margin-top:2px;">Libre en estudio esperando tarea.</div>'}<div id="selected-prompt-box" class="prompt-box" style="margin-top:6px;cursor:text;" title="Clic para seleccionar" onclick="if(typeof _selectElementText==='function')_selectElementText(this);">${escHtml(selected.prompt)}</div><div class="action-row"><button id="btn-copy-prompt" class="btn-primary" style="flex:1;" onclick="copySelectedPrompt(this)">Copiar prompt</button><button id="btn-send-prompt" class="tb-btn" onclick="if(typeof sendSelectedPromptToChat==='function')sendSelectedPromptToChat(this);else copySelectedPrompt(this);" title="Enviar directo al chat de Antigravity (MCP) o copiar">Enviar al chat</button></div><div id="prompt-copy-feedback" style="font-size:10px;color:#4A7C3A;font-weight:700;min-height:14px;margin-top:3px;">${escHtml((typeof _UI_CACHE !== "undefined" && _UI_CACHE.copyFeedback) || "")}</div></div>` : ''}<div style="display:flex;gap:6px;margin-bottom:8px;"><input id="staff-search-input" class="input-sm" placeholder="Buscar agente, esfuerzo o accion... (/)" value="${escHtml(STAFF_SEARCH)}" oninput="STAFF_SEARCH=this.value;renderStaffList();" />${PHASE_FILTER ? '<button class="tb-btn" onclick="PHASE_FILTER=0;renderDrawer();">F' + PHASE_FILTER + ' x</button>' : ''}</div><div id="staff-list"></div>`;
  renderStaffList();
}

function renderStaffList() {
  const listEl = document.getElementById("staff-list");
  if (!listEl) return;
  const filtered = STATE.staff.filter(s => (!STAFF_SEARCH || (s.name + " " + s.id + " " + s.model + " " + (s.last_effort || s.effort || "") + " " + s.duty + " " + (s.last_action || "")).toLowerCase().includes(STAFF_SEARCH.toLowerCase())) && (!PHASE_FILTER || (s.phases || []).includes(PHASE_FILTER)));
  listEl.innerHTML = filtered.map(s => { const rt = AGENTS_RUNTIME[s.id]; const eff = (rt && rt.working && rt.liveEffort) || s.last_effort || s.effort || "Medio"; return `<div class="staff-row ${s.id === SELECTED_ID ? 'selected' : ''}" onclick="selectAgent('${escHtml(s.id)}')"><div style="min-width:0;flex:1;"><div style="font-weight:700;font-size:12px;">${escHtml(s.name)} <span style="font-weight:500;color:#6F5A45;font-size:10px;">· ${escHtml(s.last_model || s.model)} (${escHtml(eff)})</span></div><div style="font-size:10px;color:${s.last_action ? '#4A7C3A' : '#6F5A45'};white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${escHtml(s.last_action || s.room)}</div></div><span class="chip">${s.dispatches || 0}</span></div>`; }).join("") || '<div style="font-size:11px;color:#6F5A45;padding:6px;">Sin coincidencias.</div>';
}

function copySelectedPrompt(btnEl) {
  const sel = STATE.staff.find(s => s.id === SELECTED_ID);
  if (!sel || !sel.prompt) return;
  const btn = btnEl || document.getElementById("btn-copy-prompt"), box = document.getElementById("selected-prompt-box");
  if (typeof copyTextSafe === "function") { copyTextSafe(sel.prompt, btn, "Copiar prompt", box); return; }
  let ok = false;
  try { const ta = document.createElement("textarea"); ta.value = sel.prompt; document.body.appendChild(ta); ta.select(); ok = document.execCommand("copy"); document.body.removeChild(ta); } catch (_) {}
  if (!ok && navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(sel.prompt).catch(() => {});
  if (btn) { btn.textContent = ok ? "Copiado!" : "Pulsa Ctrl+C"; setTimeout(() => { btn.textContent = "Copiar prompt"; }, 2000); }
}
function escHtml(v) { return String(v == null ? "" : v).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;"); }
function fmtBytes(b) { return !b ? "0 B" : (b < 1024 ? (b + " B") : ((b / 1024).toFixed(1) + " KB")); }
function notifyHostSize() { try { window.parent.postMessage({ jsonrpc: "2.0", method: "ui/notifications/size-changed", params: { height: 610 } }, "*"); } catch (_) {} }
