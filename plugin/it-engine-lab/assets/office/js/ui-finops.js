function renderFinopsTab(fin, health) {
  const realRuns = fin.real_model_runs || {}, totalReal = Object.values(realRuns).reduce((a, b) => a + b, 0);
  const totalRoster = Object.values(fin.roster_mix || {}).reduce((a, b) => a + b, 0) || 56;
  const routes = Array.isArray(health && health.recent_routes) ? health.recent_routes : [];
  const routesHtml = routes.length
    ? routes.slice(0, 5).map(r => `<div class="route-row"><span class="chip chip-model">${escHtml(r.tier || "T2")} · ${escHtml(r.effort || "Alto")}</span><span style="min-width:0;flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${escHtml(r.summary || "")}</span></div>`).join("")
    : '<div style="font-size:10px;color:#6F5A45;">Aun no hay cambios de esfuerzo registrados en esta sesion.</div>';

  const taHtml = (typeof _UI_CACHE !== "undefined" && _UI_CACHE.tokenAuditHtml) ? _UI_CACHE.tokenAuditHtml : "";
  const hoHtml = (typeof _UI_CACHE !== "undefined" && _UI_CACHE.handoffHtml) ? _UI_CACHE.handoffHtml : "";
  const repHtml = (typeof _UI_CACHE !== "undefined" && _UI_CACHE.reportHtml) ? _UI_CACHE.reportHtml : "";
  const audHtml = (typeof _UI_CACHE !== "undefined" && _UI_CACHE.auditHtml) ? _UI_CACHE.auditHtml : "";
  const ctrl = (STATE && STATE.control) || {};
  const curMode = ctrl.work_mode || "auto";
  const modeHtml = (typeof _UI_CACHE !== "undefined" && _UI_CACHE.modeHtml) ? _UI_CACHE.modeHtml : "";
  const srvVer = (STATE && STATE.server_version) || "", dskVer = (STATE && STATE.disk_version) || "";
  const staleSrvNote = (srvVer && dskVer && srvVer !== dskVer)
    ? `<div class="action-out err">Servidor v${escHtml(srvVer)} en memoria vs disco v${escHtml(dskVer)}: reinicia <code>office --serve</code> o recarga MCP.</div>`
    : "";
  const modeBtns = ["auto", "dev", "review", "research"].map(m =>
    `<button class="tb-btn ${curMode === m ? "active" : ""}" onclick="setOfficeWorkMode('${m}')">${escHtml(m)}</button>`
  ).join("");
  const ctrlCard = `<div class="card"><div class="card-title">Control · Modo, Hooks &amp; Audit /80</div>` +
    `<div style="font-size:10px;color:#6F5A45;margin-bottom:4px;">Modo activo: <b>${escHtml(curMode)}</b> · Hooks: <b>${escHtml(ctrl.hook_profile || "standard")}</b> · Instintos: <b>${ctrl.instincts_count || 0}</b> · Hookify: <b>${ctrl.hookify_count || 0}</b></div>` +
    staleSrvNote + `<div class="action-row">${modeBtns}<button class="tb-btn" onclick="runOfficeAudit()">Audit /80</button></div><div id="mode-status-out">${modeHtml}</div><div id="audit-score-out">${audHtml}</div>` +
    `${typeof renderControlExtrasHtml === "function" ? renderControlExtrasHtml(ctrl) : ""}</div>`;
  const routeMix = fin.route_model_mix || {}, totalMix = Object.values(routeMix).reduce((a, b) => a + b, 0);
  const mixHtml = totalMix > 0 ? `<div class="card"><div class="card-title">Distribucion Gemini 4 por Rutas (${totalMix} prompts)</div>` +
    ["Gemini 4 Carbon [T2/T3]", "Gemini 4 Neon [T1]", "Gemini Helium [T1_fast]", "Gemini 4 Hydrogen [T0]"].map(k => {
      const cnt = routeMix[k] || 0, pct = Math.round((cnt / totalMix) * 100);
      return `<div style="margin-bottom:5px;"><div class="card-row" style="font-size:11px;margin-bottom:2px;"><b>${escHtml(k)}</b><span>${cnt} (${pct}%)</span></div><div class="bar-track"><div class="bar-fill" style="width:${pct}%;background:#3E7EC7;"></div></div></div>`;
    }).join("") + `</div>` : "";
  const usd = fin.usd_summary || {};
  const usdLine = usd.events_counted ? `<div style="font-size:10px;color:#2F5D24;margin-bottom:4px;">FinOps Est.: <b>$${Number(usd.est_actual_usd || 0).toFixed(4)}</b> vs todo-Carbon $${Number(usd.est_all_carbon_usd || 0).toFixed(4)} (ahorro <b>$${Number(usd.est_saved_usd || 0).toFixed(4)} / ${usd.routing_saved_pct || 0}%</b>)</div>` : "";
  const rt = (STATE && STATE.runtime_telemetry) || {}, rtLive = rt.antigravity_live || {};
  const rtChips = (Array.isArray(rt.runtimes) ? rt.runtimes : []).filter(x => x.installed).map(x => `<span class="chip">${escHtml(x.label)}</span>`).join(" ") || '<span style="font-size:10px;color:#6F5A45;">Sin CLIs detectadas</span>';
  const agyFams = Array.isArray(rt.agy_model_families) ? rt.agy_model_families : [];
  const agyChips = agyFams.length ? `<div style="font-size:10px;color:#6F5A45;margin:5px 0 3px;">Disponibles en tu cuenta (<code>agy models</code>):</div><div style="display:flex;flex-wrap:wrap;gap:3px;">${agyFams.map(f => `<span class="chip chip-model">${escHtml(f)}</span>`).join("")}</div>` : "";
  const cachePct = Math.round(Number(rtLive.cache_hit_pct || 0));
  const realCard = `<div class="card"><div class="card-title">Modelo Real y Cache (Antigravity / Local)</div>` +
    (rtLive.available
      ? `<div class="card-row" style="font-size:11px;margin-bottom:3px;"><b>${escHtml(rtLive.active_model_display || "Sin detectar")} (${escHtml(rtLive.active_effort_es || "-")})</b><span>Cache ${cachePct}%</span></div>` +
        `<div class="bar-track" style="margin-bottom:4px;"><div class="bar-fill" style="width:${cachePct}%;background:#5A9446;"></div></div>` +
        `<div style="font-size:10px;color:#6F5A45;margin-bottom:5px;">in ${Number(rtLive.input_tokens || 0).toLocaleString()} · cache ${Number(rtLive.cache_read_tokens || 0).toLocaleString()} · out ${Number(rtLive.output_tokens || 0).toLocaleString()}</div>`
      : `<div style="font-size:10px;color:#6F5A45;margin-bottom:5px;">Telemetria transcript.jsonl aun no disponible.</div>`) +
    `<div style="display:flex;flex-wrap:wrap;gap:4px;">${rtChips}</div>${agyChips}</div>`;
  const totTokLine = fin.total_tokens_per_turn ? `<div class="card-row" style="font-size:10px;color:#6F5A45;margin-bottom:4px;"><span>Total con plugins activos</span><b>~${fin.total_tokens_per_turn} tok/turno</b></div>` : "";
  return ctrlCard + realCard + `<div class="card"><div class="card-title">Presupuesto de Tokens / Turno</div>` +
    `<div class="card-row" style="font-size:11px;margin-bottom:2px;"><span>Workspace estatico</span><b>~${fin.static_tokens_per_turn || 0} tok/turno</b></div>` + totTokLine +
    usdLine +
    `<div style="font-size:10px;color:${fin.duplicate_plugin_active ? "#B4690E" : "#4A7C3A"};margin-bottom:4px;">${fin.duplicate_plugin_active ? "Aviso: plugin global duplicado activo (--pause-plugin)" : "Plugin global sin duplicacion en este workspace"}</div>` +
    `<div class="action-row"><button class="tb-btn" onclick="runOfficeTokenAudit()">Auditar Tokens</button><button class="tb-btn" onclick="runOfficeHandoff()">Generar Handoff</button><button class="tb-btn" onclick="exportOfficeReport()">Exportar Reporte</button></div>` +
    `<div id="token-audit-out">${taHtml}</div><div id="handoff-out">${hoHtml}</div><div id="report-export-out">${repHtml}</div></div>` + mixHtml +
    `<div class="card"><div class="card-title">Sesion Eco vs Subagentes (${totalReal} eventos)</div><div style="font-size:10px;color:#6F5A45;margin-bottom:5px;">Subagentes delegan por tier; el chat principal usa tu selector de Antigravity.</div>` +
    [["Gemini 4 Carbon [pro]", "Gemini 4 Carbon [pro]"], ["Gemini 4 Neon [flash]", "Gemini 4 Neon [flash]"], ["Gemini Helium [flash]", "Gemini Helium [flash]"], ["Gemini 4 Hydrogen [flash_lite]", "Gemini 4 Hydrogen [flash_lite]"], ["Orquestador [inherit]", "Chat principal (heredado)"]].map(([k, lbl]) => {
      const cnt = (realRuns[k] || 0) + (k === "Gemini Helium [flash]" ? (realRuns["Gemini 4 Argon [flash]"] || 0) : 0), pct = totalReal > 0 ? Math.round((cnt / totalReal) * 100) : 0;
      return `<div style="margin-bottom:6px;"><div class="card-row" style="font-size:11px;margin-bottom:2px;"><b>${escHtml(lbl)}</b><span>${cnt} (${pct}%)</span></div><div class="bar-track"><div class="bar-fill" style="width:${pct}%;background:#5A9446;"></div></div></div>`;
    }).join("") + `</div><div class="card card-live"><div class="card-title" style="color:#4A7C3A;">Cambios Recientes de Esfuerzo (Bajo -> Muy Alto)</div>${routesHtml}</div><div class="card"><div class="card-title">Escala de Esfuerzo (${totalRoster} roles)</div>` +
    (EFFORT_MATRIX || []).map(e => `<div style="font-size:11px;padding:4px 0;border-top:1px solid #EFE9DC;"><div style="display:flex;justify-content:space-between;"><b>${escHtml(e.level)} (${escHtml(e.tier)})</b><span>${escHtml(e.model)}</span></div><div style="font-size:10px;color:#6F5A45;">${escHtml(e.desc)}</div></div>`).join("") +
    `<div style="font-size:11px;margin-top:6px;padding-top:6px;border-top:1px solid #D6CCB8;">Log tests: <b>${fmtBytes(fin.test_log_bytes || 0)}</b> · Ahorro: <b>${fmtBytes(fin.saved_test_bytes || 0)}</b> (~<b>${fin.est_saved_tokens || 0} tokens</b>)</div></div>`;
}

function _renderGateReport(rep) {
  const gates = Array.isArray(rep && rep.gates) ? rep.gates : [];
  const html = gates.map(g => {
    const cls = g.status === "PASS" ? "passed" : "";
    return `<span class="phase-pill ${cls}" title="${escHtml(g.evidence || "")}">${escHtml(g.gate)}:${escHtml(g.status)}</span>`;
  }).join(" ") || '<span style="color:#6F5A45;">Sin compuertas activas.</span>';
  if (typeof _UI_CACHE !== "undefined") _UI_CACHE.gatesHtml = html;
  const el = document.getElementById("gate-check-out");
  if (el) el.innerHTML = html;
}

function _fallbackGateReport() {
  const pg = (STATE.project && STATE.project.gates) || {};
  return {
    gates: (STATE.phases || DEFAULT_PHASES).map(p => ({
      gate: p.gate,
      status: String(pg[p.gate] || "pending").toLowerCase() === "passed" ? "PASS" : "WAIT",
      evidence: p.artifact
    }))
  };
}

function runOfficeGateCheck() {
  const outEl = document.getElementById("gate-check-out");
  if (outEl) outEl.textContent = "Verificando G1-G7...";
  if (typeof isStandaloneHttp === "function" && isStandaloneHttp()) {
    fetch("/api/gates", { cache: "no-store" })
      .then(r => r.ok ? r.json() : _fallbackGateReport())
      .then(d => _renderGateReport(d || _fallbackGateReport()))
      .catch(() => _renderGateReport(_fallbackGateReport()));
    return;
  }
  if (typeof _MCP_READY !== "undefined" && _MCP_READY && typeof mcpCallTool === "function") {
    mcpCallTool("office_run_gate_check", {})
      .then(res => _renderGateReport((res && res.structuredContent) || _fallbackGateReport()))
      .catch(() => _renderGateReport(_fallbackGateReport()));
    return;
  }
  _renderGateReport(_fallbackGateReport());
}

function _renderAuditReport(rep) {
  let html = '<div class="action-out err">Audit /80 requiere panel MCP o --serve.</div>';
  if (rep && rep.overall_score != null) {
    const acts = Array.isArray(rep.top_actions) && rep.top_actions.length ? `<div style="margin-top:3px;color:#6F5A45;">${rep.top_actions.slice(0, 2).map(escHtml).join("<br>")}</div>` : "";
    html = `<div class="action-out ok">Score: <b>${rep.overall_score}/${rep.max_score || 80}</b> (${rep.pct}% · Grade <b>${escHtml(rep.grade || "-")}</b>)${acts}</div>`;
  }
  if (typeof _UI_CACHE !== "undefined") _UI_CACHE.auditHtml = html;
  const el = document.getElementById("audit-score-out");
  if (el) el.innerHTML = html;
}

function runOfficeAudit() {
  const el = document.getElementById("audit-score-out");
  if (el) el.innerHTML = '<div class="action-out">Auditando /80...</div>';
  if (typeof isStandaloneHttp === "function" && isStandaloneHttp()) {
    fetch("/api/audit", { cache: "no-store" }).then(r => r.json()).then(_renderAuditReport).catch(() => _renderAuditReport(null));
    return;
  }
  if (typeof _MCP_READY !== "undefined" && _MCP_READY && typeof mcpCallTool === "function") {
    mcpCallTool("office_run_audit", {}).then(res => _renderAuditReport(res && res.structuredContent)).catch(() => _renderAuditReport(null));
    return;
  }
  _renderAuditReport(null);
}

function setOfficeWorkMode(mode) {
  const showMsg = (html) => {
    if (typeof _UI_CACHE !== "undefined") _UI_CACHE.modeHtml = html;
    const el = document.getElementById("mode-status-out");
    if (el) el.innerHTML = html;
  };
  showMsg('<div class="action-out">Cambiando modo a ' + escHtml(mode) + '...</div>');
  const applyRes = res => {
    if (res && res.ok) {
      if (STATE) { STATE.control = STATE.control || {}; STATE.control.work_mode = res.mode; }
      showMsg('<div class="action-out ok">Modo activo: <b>' + escHtml(res.mode) + '</b></div>');
      if (typeof renderDrawer === "function") renderDrawer();
      if (typeof pollLiveStateNow === "function") setTimeout(pollLiveStateNow, 150);
    } else {
      const errTxt = (res && (res.error || res.mcp_error)) || "Servidor antiguo en memoria: reinicia office --serve o recarga MCP.";
      showMsg('<div class="action-out err">' + escHtml(errTxt) + '</div>');
    }
  };
  if (typeof _officeApiCall === "function") {
    _officeApiCall("POST", "/api/mode", "office_set_mode", { mode }).then(applyRes).catch(() => showMsg('<div class="action-out err">No se pudo cambiar el modo.</div>'));
    return;
  }
  showMsg('<div class="action-out err">Snapshot estatico: usa --serve o panel MCP.</div>');
}

function renderWorkspaceSwitcherHtml() {
  const list = Array.isArray(STATE && STATE.workspaces_list) ? STATE.workspaces_list : [];
  if (!list.length) return "";
  const pinned = String((STATE && STATE.workspace_pinned) || "");
  const autoBtn = `<button class="tb-btn ${!pinned ? "active" : ""}" data-ws="" onclick="selectOfficeWorkspace('')">Auto (vivo)</button>`;
  const wsBtns = list.map(w => `<button class="tb-btn ${w.active ? "active" : ""}" data-ws="${escHtml(w.workspace)}" title="${escHtml(w.workspace)}" onclick="selectOfficeWorkspace(this.getAttribute('data-ws'))">${w.live_active ? "* " : ""}${escHtml(w.name)}</button>`).join("");
  const wsOut = (typeof _UI_CACHE !== "undefined" && _UI_CACHE.wsHtml) ? _UI_CACHE.wsHtml : "";
  return `<div style="margin-top:6px;"><div style="font-size:10px;color:#6F5A45;margin-bottom:4px;">Workspace Antigravity:</div><div class="action-row">${autoBtn}${wsBtns}</div><div id="ws-switch-out">${wsOut}</div></div>`;
}

function selectOfficeWorkspace(wsPath) {
  const raw = String(wsPath || "");
  const setMsg = (html) => {
    if (typeof _UI_CACHE !== "undefined") _UI_CACHE.wsHtml = html;
    const el = document.getElementById("ws-switch-out");
    if (el) el.innerHTML = html;
  };
  setMsg('<div class="action-out">Cambiando workspace...</div>');
  if (typeof _officeApiCall === "function") {
    _officeApiCall("POST", "/api/workspace/select", "office_select_workspace", { workspace_path: raw, workspace: raw }).then(rep => {
      if (rep && rep.ok) {
        if (STATE) STATE.workspace_pinned = rep.mode === "pinned" ? (rep.workspace || raw) : "";
        setMsg('<div class="action-out ok">' + (rep.mode === "auto" ? "Seguimiento automatico activo" : ("Fijado: " + escHtml(rep.workspace || raw))) + '</div>');
        if (typeof pollLiveStateNow === "function") setTimeout(pollLiveStateNow, 120);
      } else {
        setMsg('<div class="action-out err">' + escHtml((rep && (rep.error || rep.mcp_error)) || "Requiere --serve o panel MCP v6.3.1.") + '</div>');
      }
    }).catch(() => setMsg('<div class="action-out err">No se pudo cambiar workspace.</div>'));
  }
}

function renderUniversalEcosystemHtml() {
  const u = (STATE && STATE.universal) || { mode: "auto", routing_strategy: "hybrid", recommended_mode: "unconfigured", available_providers: [], available_agents: [], recent_sessions: [] };
  const modes = ["auto", "single", "hybrid", "multi"].map(m => `<button class="tb-btn ${u.mode === m ? "active" : ""}" onclick="setOfficeUniversalMode('${m}')">${m}</button>`).join("");
  const provs = (u.available_providers || []).join(", ") || "ninguno";
  const ags = (u.available_agents || []).join(", ") || "ninguno";
  const sess = (u.recent_sessions || []).slice(0, 3).map(s => `<div style="font-size:10px;color:#6F5A45;">${escHtml(s.session_id)} · ${escHtml(s.status)} (${escHtml(s.completed)})</div>`).join("");
  return `<div class="card"><div class="card-title">Universal AI & Orquestacion</div>` +
    `<div style="font-size:10px;color:#6F5A45;margin-bottom:4px;">Estrategia: <b>${escHtml(u.routing_strategy)}</b> · Sugerido: <b>${escHtml(u.recommended_mode)}</b> · Proveedores: ${escHtml(provs)} · CLIs: ${escHtml(ags)}</div>` +
    `<div class="action-row">${modes}<button class="tb-btn" onclick="runOfficeUniversalWorkflow()">Workflow dry-run</button></div>` +
    `<div id="universal-status-out" style="margin-top:4px;font-size:10px;color:#6F5A45;"></div>${sess}</div>`;
}

function setOfficeUniversalMode(mode) {
  const out = document.getElementById("universal-status-out");
  if (out) out.textContent = "Configurando modo " + mode + "...";
  _officeApiCall("POST", "/api/universal/config", "office_set_universal_config", { mode, scope: "project" }).then(rep => {
    if (rep && rep.ok) { STATE.universal = Object.assign({}, STATE.universal, { mode }); if (out) out.textContent = "Modo universal: " + mode; if (typeof renderDrawer === "function") renderDrawer(); }
    else if (out) out.textContent = (rep && (rep.error || rep.mcp_error)) || "Requiere --serve o MCP.";
  }).catch(() => { if (out) out.textContent = "Error al guardar modo universal."; });
}

function runOfficeUniversalWorkflow() {
  const out = document.getElementById("universal-status-out");
  if (out) out.textContent = "Ejecutando workflow adaptativo (dry-run)...";
  _officeApiCall("POST", "/api/universal/workflow", "office_orchestrate_workflow", { objective: "Office health check", dry_run: true }).then(rep => {
    if (rep && rep.ok) { if (out) out.textContent = "OK: " + (rep.session_id || "workflow") + " (" + (rep.mode || "dry-run") + ")"; if (typeof pollLiveStateNow === "function") setTimeout(pollLiveStateNow, 150); }
    else if (out) out.textContent = (rep && (rep.error || rep.mcp_error)) || "No disponible offline.";
  }).catch(() => { if (out) out.textContent = "Error ejecutando workflow."; });
}
