function renderFinopsTab(fin, health) {
  const realRuns = fin.real_model_runs || {}, totalReal = Object.values(realRuns).reduce((a, b) => a + b, 0);
  const totalRoster = Object.values(fin.roster_mix || {}).reduce((a, b) => a + b, 0) || 51;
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
  const modeBtns = ["auto", "dev", "review", "research"].map(m =>
    `<button class="tb-btn ${curMode === m ? "active" : ""}" onclick="setOfficeWorkMode('${m}')">${escHtml(m)}</button>`
  ).join("");
  const ctrlCard = `<div class="card"><div class="card-title">Control v6.2 · Modo, Hooks &amp; Audit /80</div>` +
    `<div style="font-size:10px;color:#6F5A45;margin-bottom:4px;">Perfil Hooks: <b>${escHtml(ctrl.hook_profile || "standard")}</b> · Instintos: <b>${ctrl.instincts_count || 0}</b> · Hookify: <b>${ctrl.hookify_count || 0}</b></div>` +
    `<div class="action-row">${modeBtns}<button class="tb-btn" onclick="runOfficeAudit()">Audit /80</button></div><div id="audit-score-out">${audHtml}</div></div>`;
  const usd = fin.usd_summary || {};
  const usdLine = usd.events_counted ? `<div style="font-size:10px;color:#2F5D24;margin-bottom:4px;">FinOps Est.: <b>$${Number(usd.est_actual_usd || 0).toFixed(4)}</b> vs todo-Carbon $${Number(usd.est_all_carbon_usd || 0).toFixed(4)} (ahorro <b>$${Number(usd.est_saved_usd || 0).toFixed(4)} / ${usd.routing_saved_pct || 0}%</b>)</div>` : "";
  return ctrlCard + `<div class="card"><div class="card-title">Presupuesto de Tokens / Turno</div>` +
    `<div style="font-size:11px;display:flex;justify-content:space-between;margin-bottom:4px;"><span>Contexto estatico workspace</span><b>~${fin.static_tokens_per_turn || 0} tok/turno</b></div>` +
    usdLine +
    `<div style="font-size:10px;color:${fin.duplicate_plugin_active ? "#B4690E" : "#4A7C3A"};margin-bottom:4px;">${fin.duplicate_plugin_active ? "Aviso: plugin global duplicado activo (--pause-plugin)" : "Plugin global sin duplicacion en este workspace"}</div>` +
    `<div class="action-row"><button class="tb-btn" onclick="runOfficeTokenAudit()">Auditar Tokens</button><button class="tb-btn" onclick="runOfficeHandoff()">Generar Handoff</button><button class="tb-btn" onclick="exportOfficeReport()">Exportar Reporte</button></div>` +
    `<div id="token-audit-out">${taHtml}</div><div id="handoff-out">${hoHtml}</div><div id="report-export-out">${repHtml}</div></div>` +
    `<div class="card"><div class="card-title">Uso Real en Antigravity (${totalReal} eventos)</div>` +
    ["Gemini 4 Carbon [pro]", "Gemini 4 Neon [flash]", "Gemini 4 Argon [flash]", "Gemini 4 Hydrogen [flash_lite]", "Orquestador [inherit]"].map(k => {
      const cnt = realRuns[k] || 0, pct = totalReal > 0 ? Math.round((cnt / totalReal) * 100) : 0;
      return `<div style="margin-bottom:6px;"><div style="display:flex;justify-content:space-between;font-size:11px;margin-bottom:2px;"><b>${escHtml(k)}</b><span>${cnt} (${pct}%)</span></div><div class="bar-track"><div class="bar-fill" style="width:${pct}%;background:#5A9446;"></div></div></div>`;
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
  const applyRes = res => {
    if (res && res.ok) {
      if (STATE) { STATE.control = STATE.control || {}; STATE.control.work_mode = res.mode; }
      if (typeof renderInspector === "function") renderInspector();
      if (typeof pollLiveStateNow === "function") setTimeout(pollLiveStateNow, 150);
    }
  };
  if (typeof isStandaloneHttp === "function" && isStandaloneHttp()) {
    fetch("/api/mode", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ mode }) }).then(r => r.json()).then(applyRes).catch(() => {});
    return;
  }
  if (typeof _MCP_READY !== "undefined" && _MCP_READY && typeof mcpCallTool === "function") {
    mcpCallTool("office_set_mode", { mode }).then(res => applyRes(res && res.structuredContent)).catch(() => {});
  }
}
