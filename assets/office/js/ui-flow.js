function toggleViewMode() {
  VIEW_MODE = VIEW_MODE === "studio" ? "flow" : "studio";
  const isFlow = VIEW_MODE === "flow";
  const flowEl = document.getElementById("flow-view");
  const cvEl = document.getElementById("canvas");
  const rbEl = document.getElementById("room-bar");
  const hbEl = document.getElementById("hud-bottom");
  const cdEl = document.getElementById("cam-dock");
  const btn = document.getElementById("btn-view");
  if (flowEl) flowEl.classList.toggle("hidden", !isFlow);
  if (cvEl) cvEl.classList.toggle("hidden", isFlow);
  if (rbEl) rbEl.classList.toggle("hidden", isFlow);
  if (hbEl) hbEl.classList.toggle("hidden", isFlow);
  if (cdEl) cdEl.classList.toggle("hidden", isFlow);
  if (btn) { btn.classList.toggle("active", isFlow); btn.setAttribute("aria-pressed", String(isFlow)); }
  if (isFlow) renderFlowView();
  else resizeCanvas();
}

function renderFlowView() {
  const el = document.getElementById("flow-view");
  if (!el) return;
  const proj = STATE.project || {}, gates = proj.gates || {}, live = STATE.live || {};
  const pNum = Number(proj.phase || 1) || 1;
  const fresh = _isLiveFresh();
  const activeEff = live.effort_es || "Alto";

  const gatesHtml = (STATE.phases || DEFAULT_PHASES).map(p => {
    const gKey = p.gate;
    const gState = String(gates[gKey] || "pending").toLowerCase();
    const isCur = proj.is_protocol_active && Number(p.num) === pNum;
    const cls = gState === "passed" ? "passed" : (isCur ? "current" : "");
    const statusTxt = gState === "passed" ? "Lista" : (isCur ? "En curso" : "Pendiente");
    return `<div class="flow-gate ${cls}" onclick="filterPhase(${p.num})" style="cursor:pointer;">
      <div style="font-weight:700;">${escHtml(gKey)} · F${p.num}</div>
      <div style="font-size:10px;opacity:0.9;">${escHtml(p.name)}</div>
      <div style="font-size:10px;margin-top:2px;font-weight:600;">${statusTxt}</div>
    </div>`;
  }).join("");

  const effHtml = (EFFORT_MATRIX || []).map(e => {
    const cls = e.level === activeEff ? "active" : "";
    return `<div class="effort-step ${cls}">
      <div style="font-weight:700;">${escHtml(e.level)} (${escHtml(e.tier)})</div>
      <div style="font-size:10px;opacity:0.85;">${escHtml(e.model)}</div>
    </div>`;
  }).join("");

  const activeSet = STATE.staff.filter(s => {
    const rt = AGENTS_RUNTIME[s.id];
    const inPh = proj.is_protocol_active && (s.phases || []).includes(pNum);
    return (rt && rt.working) || (s.dispatches || 0) > 0 || s.id === "orquestador" || s.id === live.active_agent || inPh;
  });
  const cards = (activeSet.length ? activeSet : STATE.staff.slice(0, 8)).slice(0, 12).map(s => {
    const rt = AGENTS_RUNTIME[s.id] || {};
    const working = Boolean(rt.working) && fresh;
    const mod = working ? (rt.liveModel || s.model) : (s.last_model || s.model);
    const eff = working ? (rt.liveEffort || s.effort) : (s.last_effort || s.effort || "Medio");
    const note = working ? (rt.bubbleText || live.active_summary || s.duty) : (s.last_action || s.duty);
    return `<div class="flow-card ${working ? "working" : ""}" onclick="selectAgent('${escHtml(s.id)}')">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;margin-bottom:4px;">
        <b style="font-size:12px;">${escHtml(s.name)}</b>
        <span class="chip ${working ? "chip-model" : ""}">${escHtml((MODEL_COLORS[mod] || {}).short || mod)} · ${escHtml(eff)}</span>
      </div>
      <div style="font-size:11px;color:#6F5A45;line-height:1.35;">${escHtml(note.length > 78 ? note.slice(0, 76) + "..." : note)}</div>
      <div style="font-size:10px;color:#4A7C3A;margin-top:5px;font-weight:700;">${working ? "Activo ahora" : ("Despachos: " + (s.dispatches || 0))}</div>
    </div>`;
  }).join("");

  const activePartner = live.caller && live.callee && live.caller !== live.callee ? (live.caller + " -> " + live.callee) : (live.active_agent || "orquestador");
  const handoffHtml = fresh
    ? `<div class="flow-handoff"><span><b>En curso:</b> ${escHtml(activePartner)} · ${escHtml(live.active_summary || live.current_focus || "Ejecutando")}</span><span class="chip chip-model">${escHtml(live.model_name || "Gemini 4 Carbon")} · ${escHtml(activeEff)}</span></div>`
    : "";

  const allTasks = Array.isArray(STATE.tasks) ? STATE.tasks : [];
  const tPend = allTasks.filter(t => t.status === "pending");
  const tBlk = allTasks.filter(t => t.status === "blocked");
  const tDone = allTasks.filter(t => t.status === "done" || t.done);
  const taskBoardHtml = allTasks.length
    ? `<div class="flow-sec"><div class="card-title">Tablero de Tareas SDD (${tDone.length}/${allTasks.length} listas)</div><div class="task-board">` +
      [["Pendientes", tPend], ["Bloqueadas", tBlk], ["Completadas", tDone]].map(([lbl, arr]) =>
        `<div class="task-col"><div style="font-size:10px;font-weight:700;color:#6F5A45;margin-bottom:4px;">${lbl} (${arr.length})</div>` +
        (arr.slice(0, 6).map(t => `<div class="task-pill"><b>${escHtml(t.id || "T")}</b> <span class="chip">${escHtml(t.tier || "T1")}</span> ${escHtml(String(t.title || "").slice(0, 56))}</div>`).join("") || '<div style="font-size:10px;color:#9A8873;">Sin items</div>') +
        `</div>`
      ).join("") + `</div></div>`
    : "";

  const hooksOk = STATE.health && STATE.health.hooks_alive;
  const miniLogo = '<svg viewBox="0 0 256 256" width="16" height="16" style="border-radius:4px;vertical-align:middle;"><rect x="8" y="8" width="240" height="240" rx="52" fill="#3B2818"/><polygon points="128,48 198,88 128,128 58,88" fill="#F6CE55" stroke="#3B2818" stroke-width="8"/><circle cx="128" cy="128" r="24" fill="#5B9CE6"/></svg>';
  el.innerHTML = `
    <div class="flow-sec">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:8px;">
        <div class="card-title" style="margin:0;display:flex;align-items:center;gap:6px;">${miniLogo}<span>Pipeline /protocol (G1 -> G7)</span></div>
        <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;">
          <span class="chip ${hooksOk ? "chip-model" : ""}">Hooks ${hooksOk ? "ACTIVO" : "EN ESPERA"}</span>
          <span class="chip">${escHtml(proj.display_name || "Workspace activo")} · ${proj.is_protocol_active ? ("Fase " + pNum + "/7") : "Tarea Rapida"}</span>
          <button id="btn-copy-reset" class="tb-btn" onclick="copyResetCli()" title="Copiar comando para reiniciar protocolo">Copiar reset CLI</button>
        </div>
      </div>
      ${handoffHtml}
      <div class="flow-gates">${gatesHtml}</div>
    </div>
    ${taskBoardHtml}
    <div class="flow-sec">
      <div class="card-title">Conocimiento / Esfuerzo Adaptativo Activo</div>
      <div class="flow-effort">${effHtml}</div>
    </div>
    <div class="flow-sec">
      <div class="card-title">Especialistas Relevantes (${activeSet.length} de ${STATE.staff.length})</div>
      <div class="flow-grid">${cards}</div>
    </div>`;
}

function copyResetCli(btnEl) {
  const cmd = "python scripts/harness_cli.py reset --idle";
  if (typeof copyTextSafe === "function") {
    copyTextSafe(cmd, btnEl || document.getElementById("btn-copy-reset"), "Copiar reset CLI");
  }
}
