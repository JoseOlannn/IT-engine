let _LAST_HANDOFF_TEXT = "", _COPY_TIMER = null;
const _UI_CACHE = {
  gatesHtml: "", doctorHtml: "", tokenAuditHtml: "", handoffHtml: "", reportHtml: "", auditHtml: "",
  artifactHtml: "", copyFeedback: "", guardInput: "",
  guardResultHtml: "Evalua cualquier comando sin ejecutarlo contra las 124 reglas."
};

function _legacyCopy(text) {
  try {
    const ta = document.createElement("textarea");
    ta.value = text; ta.setAttribute("readonly", ""); ta.style.cssText = "position:fixed;top:-9999px;left:-9999px;opacity:0;";
    document.body.appendChild(ta); ta.focus(); ta.select(); ta.setSelectionRange(0, text.length);
    const ok = document.execCommand("copy"); document.body.removeChild(ta); return Boolean(ok);
  } catch (_) { return false; }
}
function _selectElementText(el) {
  if (!el) return;
  try {
    if (typeof el.select === "function") { el.focus(); el.select(); return; }
    if (window.getSelection && document.createRange) { const r = document.createRange(); r.selectNodeContents(el); const s = window.getSelection(); s.removeAllRanges(); s.addRange(r); }
  } catch (_) {}
}
function _setCopyFeedback(msg) {
  _UI_CACHE.copyFeedback = msg || "";
  const fb = document.getElementById("prompt-copy-feedback");
  if (fb) fb.textContent = _UI_CACHE.copyFeedback;
  if (_COPY_TIMER) clearTimeout(_COPY_TIMER);
  if (msg) _COPY_TIMER = setTimeout(() => { _UI_CACHE.copyFeedback = ""; const el = document.getElementById("prompt-copy-feedback"); if (el) el.textContent = ""; }, 2600);
}

function copyTextSafe(text, btnEl, idleLabel, boxEl) {
  const val = String(text || "");
  if (!val) return Promise.resolve(false);
  const finish = ok => {
    if (!ok && boxEl) _selectElementText(boxEl);
    _setCopyFeedback(ok ? "Copiado al portapapeles" : "Texto seleccionado: pulsa Ctrl+C");
    if (btnEl) { btnEl.textContent = ok ? "Copiado!" : "Pulsa Ctrl+C"; setTimeout(() => { btnEl.textContent = idleLabel || "Copiar"; }, 2200); }
    return ok;
  };
  const liveHost = (typeof isStandaloneHttp === "function" && isStandaloneHttp()) || (typeof _MCP_READY !== "undefined" && _MCP_READY);
  if (liveHost) {
    return _officeApiCall("POST", "/api/copy", "office_copy_text", { text: val }).then(rep => {
      if (rep && rep.ok) return finish(true);
      if (_legacyCopy(val)) return finish(true);
      if (navigator.clipboard && navigator.clipboard.writeText) return navigator.clipboard.writeText(val).then(() => finish(true)).catch(() => finish(false));
      return finish(false);
    }).catch(() => finish(_legacyCopy(val)));
  }
  if (_legacyCopy(val)) return Promise.resolve(finish(true));
  if (navigator.clipboard && navigator.clipboard.writeText) {
    return navigator.clipboard.writeText(val).then(() => finish(true)).catch(() => finish(false));
  }
  return Promise.resolve(finish(false));
}

function sendSelectedPromptToChat(btnEl) {
  const sel = STATE.staff.find(s => s.id === SELECTED_ID);
  if (!sel || !sel.prompt) return;
  if (typeof _MCP_READY !== "undefined" && _MCP_READY && typeof mcpSendMessage === "function") {
    if (btnEl) btnEl.textContent = "Enviando...";
    mcpSendMessage(sel.prompt).then(() => {
      _setCopyFeedback("Enviado al chat de Antigravity");
      if (btnEl) { btnEl.textContent = "Enviado!"; setTimeout(() => { btnEl.textContent = "Enviar al chat"; }, 2000); }
    }).catch(() => {
      if (btnEl) btnEl.textContent = "Enviar al chat";
      copySelectedPrompt(document.getElementById("btn-copy-prompt"));
    });
    return;
  }
  copySelectedPrompt(document.getElementById("btn-copy-prompt"));
}

function _officeApiCall(httpMethod, httpPath, mcpTool, bodyObj) {
  if (typeof isStandaloneHttp === "function" && isStandaloneHttp()) {
    const opts = { method: httpMethod, cache: "no-store", headers: {} };
    if (httpMethod === "POST") { opts.headers["Content-Type"] = "application/json"; opts.body = JSON.stringify(bodyObj || {}); }
    return fetch(httpPath, opts).then(r => r.json().then(d => (r.ok || (d && d.ok === false)) ? d : Object.assign({ ok: false, status: r.status }, d || {})).catch(() => ({ ok: r.ok, status: r.status, error: "HTTP " + r.status })));
  }
  if (typeof _MCP_READY !== "undefined" && _MCP_READY && typeof mcpCallTool === "function") {
    return mcpCallTool(mcpTool, bodyObj || {}).then(res => {
      if (res && res.isError && !res.structuredContent) { return { mcp_error: ((res.content || [])[0] || {}).text || "MCP error", ok: false }; }
      return (res && res.structuredContent) || res || {};
    });
  }
  return Promise.resolve({ offline: true });
}

function _setUiSlot(key, elId, html) {
  _UI_CACHE[key] = html;
  const el = document.getElementById(elId);
  if (el) el.innerHTML = html;
}
function quickRunDoctor() { openInspector("overview"); setTimeout(runOfficeDoctor, 30); }
function quickRunHandoff() { openInspector("finops"); setTimeout(runOfficeHandoff, 30); }
function copyHandoffText(btnEl) { copyTextSafe(_LAST_HANDOFF_TEXT, btnEl || document.getElementById("btn-copy-ho"), "Copiar"); }
function closeArtifactPreview() { _setUiSlot("artifactHtml", "artifact-preview-out", ""); }

function runOfficeDoctor() {
  _setUiSlot("doctorHtml", "doctor-check-out", '<span style="color:#6F5A45;">Ejecutando validate.py...</span>');
  _officeApiCall("GET", "/api/doctor", "office_run_doctor", {}).then(rep => {
    if (rep.offline || rep.mcp_error) { _setUiSlot("doctorHtml", "doctor-check-out", '<span class="chip">Ejecuta <code>python scripts/install_antigravity.py --check</code></span>'); return; }
    const ok = Boolean(rep.ok || rep.returncode === 0);
    const tail = String(rep.output || "").split(/\r?\n/).filter(Boolean).slice(-2).join(" | ") || (ok ? "Doctor PASS" : "Doctor FAIL");
    _setUiSlot("doctorHtml", "doctor-check-out", `<span class="chip ${ok ? "guard-badge-allow" : "guard-badge-deny"}">${ok ? "DOCTOR PASS" : "DOCTOR FAIL"}</span> <span style="font-size:10px;color:#6F5A45;">${escHtml(tail.slice(0, 140))}</span>`);
  }).catch(() => _setUiSlot("doctorHtml", "doctor-check-out", '<span class="chip guard-badge-ask">Recarga MCP o abre --serve</span>'));
}

function runOfficeTokenAudit() {
  _setUiSlot("tokenAuditHtml", "token-audit-out", '<div style="font-size:10px;color:#6F5A45;margin-top:4px;">Auditando fuentes de tokens...</div>');
  _officeApiCall("GET", "/api/token-audit", "office_token_audit", {}).then(rep => {
    if (rep.offline || rep.mcp_error) { _setUiSlot("tokenAuditHtml", "token-audit-out", `<div style="font-size:10px;margin-top:5px;">Workspace local: <b>~${(STATE.finops || {}).static_tokens_per_turn || 0} tok/turno</b> · <code>harness_cli.py token-audit</code></div>`); return; }
    const srcs = (rep.sources || []).filter(s => s.enabled && s.tokens > 0).slice(0, 6);
    const maxTok = Math.max(1, ...srcs.map(s => s.tokens || 0));
    const bars = srcs.map(s => `<div style="margin-top:4px;"><div style="display:flex;justify-content:space-between;font-size:10px;"><span>${escHtml(s.name)}</span><b>~${s.tokens} tok</b></div><div class="bar-track"><div class="bar-fill" style="width:${Math.max(4, Math.round((s.tokens / maxTok) * 100))}%;background:#3E7EC7;"></div></div></div>`).join("");
    _setUiSlot("tokenAuditHtml", "token-audit-out", `<div style="font-size:10px;margin-top:5px;">Total: <b>~${rep.total_tokens_per_turn || 0} tok/turno</b> · Ahorro posible: <b>~${rep.potential_savings_tokens_per_turn || 0} tok</b></div>${bars}`);
  }).catch(() => _setUiSlot("tokenAuditHtml", "token-audit-out", '<div style="font-size:10px;margin-top:4px;">Recarga MCP o usa <code>harness_cli.py token-audit</code></div>'));
}

function runOfficeHandoff() {
  _setUiSlot("handoffHtml", "handoff-out", '<div style="font-size:10px;color:#6F5A45;margin-top:4px;">Generando HANDOFF.md...</div>');
  _officeApiCall("POST", "/api/handoff", "office_generate_handoff", {}).then(rep => {
    if (rep.offline || rep.mcp_error) {
      const proj = STATE.project || {};
      _LAST_HANDOFF_TEXT = `# Session Handoff — ${proj.display_name || "workspace"}\n- Phase: ${proj.phase || 0}/7 | Branch: ${proj.branch || "n/a"}\n- Next: ${proj.next || "-"}`;
      _setUiSlot("handoffHtml", "handoff-out", `<div style="display:flex;justify-content:space-between;align-items:center;gap:6px;margin-top:5px;"><span class="chip guard-badge-ask">HANDOFF RESUMEN</span><button class="tb-btn" id="btn-copy-ho" onclick="copyHandoffText(this)">Copiar</button></div><pre class="code-preview">${escHtml(_LAST_HANDOFF_TEXT)}</pre>`);
      return;
    }
    _LAST_HANDOFF_TEXT = String(rep.content || "");
    _setUiSlot("handoffHtml", "handoff-out", `<div style="display:flex;justify-content:space-between;align-items:center;gap:6px;margin-top:5px;"><span class="chip guard-badge-allow">HANDOFF (${rep.lines || 0}L · ~${rep.est_tokens || 0} tok)</span><button class="tb-btn" id="btn-copy-ho" onclick="copyHandoffText(this)">Copiar</button></div>` + (_LAST_HANDOFF_TEXT ? `<pre class="code-preview">${escHtml(_LAST_HANDOFF_TEXT.slice(0, 1200))}</pre>` : ""));
  }).catch(() => _setUiSlot("handoffHtml", "handoff-out", '<div style="font-size:10px;margin-top:4px;">Error al generar HANDOFF.md.</div>'));
}

function _localGuardFallback(cmd) {
  const rules = Array.isArray(STATE.policy_rules) ? STATE.policy_rules : [];
  let askHit = null;
  for (let i = 0; i < rules.length; i++) {
    const r = rules[i], pat = r.pattern || r.p || "", act = String(r.action || r.d || "ask").toLowerCase();
    try { if (pat && new RegExp(pat, "i").test(cmd)) { if (act === "deny") return { decision: "deny", reason: r.r || pat }; if (!askHit) askHit = { decision: "force_ask", reason: r.r || pat }; } } catch (_) {}
  }
  return askHit || { decision: "allow", reason: "allowed by local policy check" };
}

function renderGuardTesterHtml() {
  return `<div class="card card-live"><div class="card-title" style="color:#4A7C3A;">Simulador de Guardrails (Dry-Run)</div>` +
    `<div style="display:flex;gap:6px;"><input id="guard-cmd-input" class="input-sm" placeholder="Ej: rm -rf / o terraform apply" value="${escHtml(_UI_CACHE.guardInput)}" oninput="_UI_CACHE.guardInput=this.value;" onkeydown="if(event.key==='Enter')testOfficeGuardrail();" />` +
    `<button class="tb-btn" onclick="testOfficeGuardrail()">Probar</button></div>` +
    `<div id="guard-test-out" style="margin-top:6px;font-size:10px;color:#6F5A45;">${_UI_CACHE.guardResultHtml}</div></div>`;
}

function _renderGuardResult(res) {
  const dec = String(res.decision || "allow").toLowerCase();
  const cls = dec === "deny" ? "guard-badge-deny" : (dec === "allow" ? "guard-badge-allow" : "guard-badge-ask");
  _setUiSlot("guardResultHtml", "guard-test-out", `<span class="chip ${cls}">${escHtml(dec.toUpperCase())}</span> <span>${escHtml(res.reason || "")}</span>`);
}

function testOfficeGuardrail() {
  const inp = document.getElementById("guard-cmd-input");
  const cmd = (inp ? inp.value : _UI_CACHE.guardInput).trim();
  if (!cmd) return;
  _UI_CACHE.guardInput = cmd;
  _setUiSlot("guardResultHtml", "guard-test-out", "Evaluando politica...");
  _officeApiCall("POST", "/api/guard", "office_test_guard", { command: cmd })
    .then(rep => _renderGuardResult((rep.offline || rep.mcp_error) ? _localGuardFallback(cmd) : rep))
    .catch(() => _renderGuardResult(_localGuardFallback(cmd)));
}

function previewOfficeArtifact(name) {
  _setUiSlot("artifactHtml", "artifact-preview-out", '<div class="code-preview">Cargando ' + escHtml(name) + '...</div>');
  _officeApiCall("GET", "/api/artifact?name=" + encodeURIComponent(name), "office_read_artifact", { name }).then(rep => {
    if (rep.offline || rep.mcp_error) { _setUiSlot("artifactHtml", "artifact-preview-out", '<div class="code-preview">Vista previa disponible en --serve o tras recargar el panel MCP.</div>'); return; }
    if (!rep.ok) { _setUiSlot("artifactHtml", "artifact-preview-out", '<div class="code-preview">' + escHtml(rep.error || "No disponible") + '</div>'); return; }
    const openBtn = rep.file_uri ? `<button class="tb-btn" onclick="openArtifactInIde('${escHtml(rep.file_uri)}',this)">Abrir IDE</button>` : "";
    _setUiSlot("artifactHtml", "artifact-preview-out", `<div style="display:flex;justify-content:space-between;align-items:center;gap:4px;margin-top:6px;"><b style="font-size:10px;min-width:0;overflow:hidden;text-overflow:ellipsis;">${escHtml(rep.path || name)} (${rep.lines || 0}L)</b><span style="display:flex;gap:4px;">${openBtn}<button class="tb-btn" onclick="closeArtifactPreview()">Ocultar</button></span></div><pre class="code-preview">${escHtml(String(rep.content || "").slice(0, 1800))}</pre>`);
  }).catch(() => _setUiSlot("artifactHtml", "artifact-preview-out", '<div class="code-preview">No se pudo leer el artefacto.</div>'));
}

function openArtifactInIde(uri, btnEl) {
  if (!uri) return;
  if (typeof _MCP_READY !== "undefined" && _MCP_READY && typeof mcpOpenWorkspaceFile === "function") {
    mcpOpenWorkspaceFile(uri).then(r => { if (btnEl) { btnEl.textContent = (r && r.isError) ? "Solo panel" : "Abierto"; setTimeout(() => { btnEl.textContent = "Abrir IDE"; }, 1800); } }).catch(() => { if (btnEl) btnEl.textContent = "Solo IDE"; });
    return;
  }
  copyTextSafe(uri, btnEl, "Abrir IDE");
}

function renderProjectSwitcherHtml(proj) {
  const list = Array.isArray(STATE.projects_list) ? STATE.projects_list : [];
  if (list.length < 2) return "";
  const btns = list.map(p => `<button class="tb-btn ${p.slug === proj.slug ? "active" : ""}" onclick="switchOfficeProject('${escHtml(p.slug)}')">${escHtml(p.slug)}</button>`).join("");
  return `<div style="margin-top:6px;"><div style="font-size:10px;color:#6F5A45;margin-bottom:4px;">Cambiar proyecto:</div><div class="action-row">${btns}</div><div id="proj-switch-out" style="font-size:10px;color:#6F5A45;margin-top:3px;"></div></div>`;
}

function switchOfficeProject(slug) {
  if (!slug) return;
  const outEl = document.getElementById("proj-switch-out");
  if (outEl) outEl.textContent = "Cambiando a " + slug + "...";
  _officeApiCall("POST", "/api/project/switch", "office_switch_project", { slug }).then(rep => {
    if (rep && rep.ok) {
      if (STATE && STATE.project) { STATE.project.slug = slug; STATE.project.name = slug; STATE.project.display_name = slug; }
      if (outEl) outEl.textContent = "Proyecto activo: " + slug;
      if (typeof renderDrawer === "function") renderDrawer();
      if (typeof pollLiveStateNow === "function") setTimeout(pollLiveStateNow, 150);
    } else if (outEl) { outEl.textContent = "Snapshot estatico: usa --serve o MCP para cambiar proyecto."; }
  }).catch(() => { if (outEl) outEl.textContent = "No se pudo cambiar proyecto."; });
}

function exportOfficeReport() {
  _setUiSlot("reportHtml", "report-export-out", '<div style="font-size:10px;color:#6F5A45;margin-top:4px;">Generando PROJECT-REPORT.md...</div>');
  _officeApiCall("POST", "/api/report", "office_export_report", {}).then(rep => {
    if (rep.offline || rep.mcp_error) { _setUiSlot("reportHtml", "report-export-out", '<div style="font-size:10px;margin-top:4px;">Ejecuta <code>harness_cli.py report</code></div>'); return; }
    const openBtn = rep.file_uri ? `<button class="tb-btn" onclick="openArtifactInIde('${escHtml(rep.file_uri)}',this)">Abrir IDE</button>` : "";
    _setUiSlot("reportHtml", "report-export-out", `<div style="display:flex;justify-content:space-between;align-items:center;gap:6px;margin-top:5px;"><span class="chip guard-badge-allow">PROJECT-REPORT.md (${rep.lines || 0}L)</span>${openBtn}</div>`);
  }).catch(() => _setUiSlot("reportHtml", "report-export-out", '<div style="font-size:10px;margin-top:4px;">Error al exportar reporte.</div>'));
}
