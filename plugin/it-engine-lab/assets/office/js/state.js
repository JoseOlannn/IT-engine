let STATE = /*__OFFICE_STATE_JSON__*/ {};
let CURRENT_THEME = "day";
let INSPECTOR_OPEN = typeof window === "undefined" ? true : window.innerWidth >= 1120;
let ACTIVE_TAB = "overview";
let SELECTED_ID = "orquestador";
let HOVER_ID = null;
let STAFF_SEARCH = "";
let PHASE_FILTER = 0;
let ACTIVE_ROOM = "all";
let TRANSPORT_MODE = "snapshot";
let LAST_LIVE_SYNC_MS = 0;
let FOCUS_MODE = true;
let VIEW_MODE = "studio";
let AUTO_FOLLOW = true;
let LAST_AUTO_ROOM = "";

function mergeStateDefaults(raw) {
  const s = (raw && typeof raw === "object") ? raw : {};
  const dispatches = s.dispatches || {}, staffAct = s.staff_activity || {};
  const baseStaff = (Array.isArray(s.staff) && s.staff.length) ? s.staff : DEFAULT_STAFF;
  const staffById = {};
  DEFAULT_STAFF.forEach(d => { staffById[d.id] = d; });

  s.staff = baseStaff.map(item => {
    const def = staffById[item.id] || {}, extra = staffAct[item.id] || {};
    return Object.assign({}, def, item, {
      dispatches: item.dispatches != null ? item.dispatches : (extra.dispatches != null ? extra.dispatches : (dispatches[item.id] || 0)),
      last_action: item.last_action || extra.last_action || "",
      last_model: item.last_model || extra.last_model || def.model || "",
      effort: item.effort || def.effort || "Medio",
      last_effort: item.last_effort || extra.last_effort || item.effort || def.effort || "Medio",
      recent_actions: Array.isArray(item.recent_actions) ? item.recent_actions : (Array.isArray(extra.recent_actions) ? extra.recent_actions : [])
    });
  });

  if (!Array.isArray(s.phases) || !s.phases.length) s.phases = DEFAULT_PHASES;
  if (!s.project) s.project = {name:"none", display_name:"Workspace activo", slug:"none", phase:1, phase_status:"idle", gates:{}, next:"", logs:[], branch:""};
  if (!s.project.display_name) s.project.display_name = (s.project.name && s.project.name !== "none") ? s.project.name : (s.workspace_name ? (s.workspace_name + " · Modo Tarea Rápida") : "Workspace activo");
  if (!s.live || typeof s.live !== "object") {
    s.live = {status:"idle", active_agent:"orquestador", caller:"", callee:"", active_tool:"", active_target:"", active_summary:"", model_slot:"inherit", model_name:"Gemini 4 Carbon", tier:"T2", effort:"high", effort_es:"Alto", current_focus:"", steps:[], stale_seconds:999};
  }
  const effRow = (typeof EFFORT_MATRIX !== "undefined" ? EFFORT_MATRIX : []).find(e => e.tier === s.live.tier);
  if (!s.live.effort && effRow) s.live.effort = effRow.key;
  if (!s.live.effort_es) s.live.effort_es = effRow ? effRow.level : "Alto";
  if (!s.metrics) s.metrics = {skills_count:59, subagents_count:17, roles_count:38, staff_count:56, policy_total:124, policy_deny:24, policy_ask:100, guard_blocks:0, guard_asks:0, commands_ok:0, agent_runs:0, unverified:false};
  if (!s.health) s.health = {hooks_alive:false, stale_seconds:999, last_event_ts:"", real_subagent_runs:0, route_counts:{T0:0,T1_fast:0,T1:0,T2:0,T3:0}, recent_routes:[]};
  if (!s.finops) s.finops = {roster_mix:{"Gemini 4 Hydrogen":5,"Gemini Helium":8,"Gemini 4 Neon":23,"Gemini 4 Carbon":20}, model_mix:{}, real_model_runs:{}, test_log_bytes:0, saved_test_bytes:0, est_saved_tokens:0};
  if (!s.finops.real_model_runs) s.finops.real_model_runs = {};
  if (!Array.isArray(s.audit)) s.audit = [];
  if (!Array.isArray(s.activity_feed)) s.activity_feed = [];
  if (!Array.isArray(s.tasks)) s.tasks = [];
  if (!Array.isArray(s.artifacts)) s.artifacts = [];
  if (!s.runtime_telemetry) s.runtime_telemetry = { runtimes: [], installed_ids: [], antigravity_live: { available: false } };
  return s;
}

STATE = mergeStateDefaults(STATE);

function _ctrlMsg(cacheKey, elId, html) {
  if (typeof _UI_CACHE !== "undefined") _UI_CACHE[cacheKey] = html;
  const el = document.getElementById(elId);
  if (el) el.innerHTML = html;
  const sr = document.getElementById("sr-live");
  if (sr) sr.textContent = String(html || "").replace(/<[^>]+>/g, " ").replace(/\s+/g, " ").trim().slice(0, 180);
}

function setOfficeHookProfile(profile) {
  _ctrlMsg("hpHtml", "hp-status-out", '<div class="action-out">Aplicando perfil ' + escHtml(profile) + '...</div>');
  if (typeof _officeApiCall !== "function") return;
  _officeApiCall("POST", "/api/hook-profile", "office_set_hook_profile", { profile }).then(res => {
    if (res && res.ok) {
      STATE.control = STATE.control || {}; STATE.control.hook_profile = res.profile || profile;
      _ctrlMsg("hpHtml", "hp-status-out", '<div class="action-out ok">Perfil Hooks: <b>' + escHtml(STATE.control.hook_profile) + '</b></div>');
      if (typeof renderDrawer === "function") renderDrawer();
      if (typeof pollLiveStateNow === "function") setTimeout(pollLiveStateNow, 150);
    } else _ctrlMsg("hpHtml", "hp-status-out", '<div class="action-out err">' + escHtml((res && (res.error || res.mcp_error)) || "Requiere --serve o MCP v6.4") + '</div>');
  }).catch(() => _ctrlMsg("hpHtml", "hp-status-out", '<div class="action-out err">Error cambiando perfil.</div>'));
}

function runOfficeCheckpoint(action, name) {
  _ctrlMsg("cpHtml", "cp-status-out", '<div class="action-out">Ejecutando checkpoint (' + escHtml(action) + ')...</div>');
  if (typeof _officeApiCall !== "function") return;
  _officeApiCall("POST", "/api/checkpoint", "office_checkpoint", { action, name: name || "" }).then(res => {
    if (res && res.ok) {
      let msg = "Checkpoints: " + (res.count != null ? res.count : 0);
      if (res.checkpoint && action === "create") msg = "Creado <b>" + escHtml(res.checkpoint.name) + "</b> (" + escHtml(res.checkpoint.sha) + ")";
      else if (res.checkpoint && action === "verify") msg = "Verificado <b>" + escHtml(res.checkpoint.name) + "</b> · Gates " + res.gates_now + "/7 · Dirty " + res.dirty_count;
      _ctrlMsg("cpHtml", "cp-status-out", '<div class="action-out ok">' + msg + '</div>');
      if (typeof pollLiveStateNow === "function") setTimeout(pollLiveStateNow, 150);
    } else _ctrlMsg("cpHtml", "cp-status-out", '<div class="action-out err">' + escHtml((res && (res.error || res.mcp_error)) || "Sin checkpoints") + '</div>');
  }).catch(() => _ctrlMsg("cpHtml", "cp-status-out", '<div class="action-out err">Error en checkpoint.</div>'));
}

function reinforceOfficeInstinct(id) {
  if (!id || typeof _officeApiCall !== "function") return;
  _officeApiCall("POST", "/api/instincts", "office_manage_instincts", { action: "reinforce", id }).then(res => {
    if (res && res.ok) {
      _ctrlMsg("instHtml", "inst-status-out", '<div class="action-out ok">Reforzado <b>' + escHtml(id) + '</b> (' + res.confidence + ')</div>');
      if (typeof pollLiveStateNow === "function") setTimeout(pollLiveStateNow, 120);
    }
  }).catch(() => {});
}

function addQuickInstinct() {
  const idEl = document.getElementById("inst-id-in"), ruleEl = document.getElementById("inst-rule-in");
  const iid = (idEl ? idEl.value : "").trim(), rule = (ruleEl ? ruleEl.value : "").trim();
  if (!iid || !rule || typeof _officeApiCall !== "function") { _ctrlMsg("instHtml", "inst-status-out", '<div class="action-out err">Escribe id y regla.</div>'); return; }
  _officeApiCall("POST", "/api/instincts", "office_manage_instincts", { action: "add", id: iid, rule }).then(res => {
    if (res && res.ok) {
      _ctrlMsg("instHtml", "inst-status-out", '<div class="action-out ok">Guardado instinto <b>' + escHtml(res.id || iid) + '</b></div>');
      if (idEl) idEl.value = "";
      if (ruleEl) ruleEl.value = "";
      if (typeof pollLiveStateNow === "function") setTimeout(pollLiveStateNow, 120);
    } else _ctrlMsg("instHtml", "inst-status-out", '<div class="action-out err">' + escHtml((res && res.error) || "Error") + '</div>');
  }).catch(() => {});
}

function renderControlExtrasHtml(ctrl) {
  const curHp = ctrl.hook_profile || "standard", cps = Array.isArray(ctrl.checkpoints_list) ? ctrl.checkpoints_list : [];
  const insts = Array.isArray(ctrl.instincts_list) ? ctrl.instincts_list : [];
  const hpBtns = ["minimal", "standard", "strict"].map(p => `<button class="tb-btn ${curHp === p ? "active" : ""}" onclick="setOfficeHookProfile('${p}')">${escHtml(p)}</button>`).join("");
  const instRows = insts.slice(0, 4).map(i => `<div style="display:flex;justify-content:space-between;align-items:center;gap:4px;font-size:10px;padding:3px 0;border-top:1px solid #EFE9DC;"><span title="${escHtml(i.action)}"><b>${escHtml(i.id)}</b> (${Number(i.confidence).toFixed(1)})</span><button class="tb-btn" style="padding:1px 6px;font-size:9.5px;" onclick="reinforceOfficeInstinct('${escHtml(i.id)}')">+0.1</button></div>`).join("");
  const hpOut = (typeof _UI_CACHE !== "undefined" && _UI_CACHE.hpHtml) || "", cpOut = (typeof _UI_CACHE !== "undefined" && _UI_CACHE.cpHtml) || "", iOut = (typeof _UI_CACHE !== "undefined" && _UI_CACHE.instHtml) || "";
  return `<div style="margin-top:6px;padding-top:6px;border-top:1px solid #EFE9DC;"><div style="font-size:10px;color:#6F5A45;margin-bottom:3px;">Perfil Hooks:</div><div class="action-row">${hpBtns}</div><div id="hp-status-out">${hpOut}</div></div>` +
    `<div style="margin-top:6px;padding-top:6px;border-top:1px solid #EFE9DC;"><div style="font-size:10px;color:#6F5A45;margin-bottom:3px;">Checkpoints Git (${cps.length}):</div><div class="action-row"><button class="tb-btn" onclick="runOfficeCheckpoint('create')">Crear CP</button><button class="tb-btn" onclick="runOfficeCheckpoint('verify')">Verificar ultimo</button></div><div id="cp-status-out">${cpOut}</div></div>` +
    `<div style="margin-top:6px;padding-top:6px;border-top:1px solid #EFE9DC;"><div style="font-size:10px;color:#6F5A45;margin-bottom:3px;">Instintos (${ctrl.instincts_count || 0}):</div>${instRows}<div style="display:flex;gap:4px;margin-top:4px;"><input id="inst-id-in" class="input-sm" style="max-width:95px;padding:3px 6px;font-size:10px;" placeholder="id-regla" /><input id="inst-rule-in" class="input-sm" style="padding:3px 6px;font-size:10px;" placeholder="regla corta..." /><button class="tb-btn" onclick="addQuickInstinct()">+</button></div><div id="inst-status-out">${iOut}</div></div>`;
}

function dispatchCompanySquad(squadId) {
  _ctrlMsg("sqHtml", "squad-out", '<div class="action-out">Preparando squad ' + escHtml(squadId) + '...</div>');
  if (typeof _officeApiCall !== "function") return;
  const tgtEl = document.getElementById("squad-target-in");
  const target = (tgtEl ? tgtEl.value : "").trim() || "demo";
  _officeApiCall("POST", "/api/squad", "office_run_squad", { squad: squadId, target, apply: true }).then(res => {
    if (res && res.ok) {
      const pTxt = String(res.prompt || "");
      _ctrlMsg("sqHtml", "squad-out", '<div class="action-out ok">Escrito <b>' + escHtml(res.deliverable_rel || "") + '</b><div style="margin-top:3px;font-size:9.5px;">' + escHtml(pTxt) + '</div></div>');
      if (typeof _copyTextFallback === "function") _copyTextFallback(pTxt);
    } else _ctrlMsg("sqHtml", "squad-out", '<div class="action-out err">' + escHtml((res && (res.error || res.mcp_error)) || "Requiere --serve o MCP v7.0") + '</div>');
  }).catch(() => _ctrlMsg("sqHtml", "squad-out", '<div class="action-out err">Error lanzando squad.</div>'));
}

function saveOfficeCompany() {
  const nEl = document.getElementById("co-name-in"), sEl = document.getElementById("co-stack-in");
  const name = (nEl ? nEl.value : "").trim(), stack = (sEl ? sEl.value : "").trim();
  if (!name || typeof _officeApiCall !== "function") { _ctrlMsg("coHtml", "co-out", '<div class="action-out err">Escribe nombre de empresa.</div>'); return; }
  _officeApiCall("POST", "/api/company", "office_set_company", { name, stack }).then(res => {
    if (res && res.ok) {
      STATE.company = Object.assign({}, STATE.company || {}, { configured: true, name, stack });
      _ctrlMsg("coHtml", "co-out", '<div class="action-out ok">Guardada <b>' + escHtml(name) + '</b></div>');
      if (typeof renderDrawer === "function") renderDrawer();
      if (typeof pollLiveStateNow === "function") setTimeout(pollLiveStateNow, 150);
    } else _ctrlMsg("coHtml", "co-out", '<div class="action-out err">' + escHtml((res && (res.error || res.mcp_error)) || "Error guardando empresa") + '</div>');
  }).catch(() => _ctrlMsg("coHtml", "co-out", '<div class="action-out err">Error guardando empresa.</div>'));
}

function exportOfficeSquadPdf(filename) {
  _ctrlMsg("sqHtml", "squad-out", '<div class="action-out">Exportando HTML/PDF...</div>');
  if (typeof isStandaloneHttp === "function" && isStandaloneHttp()) {
    fetch("/api/squad-export", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ file: filename }) })
      .then(r => r.json()).then(res => {
        if (res && res.ok) _ctrlMsg("sqHtml", "squad-out", '<div class="action-out ok">HTML/PDF listo: <b>' + escHtml(String(res.output || "").split(/[\\/]/).pop()) + '</b> (' + (res.bytes || 0) + ' B)</div>');
        else _ctrlMsg("sqHtml", "squad-out", '<div class="action-out err">' + escHtml((res && res.error) || "Error exportando PDF") + '</div>');
      }).catch(() => _ctrlMsg("sqHtml", "squad-out", '<div class="action-out err">Error de red al exportar.</div>'));
    return;
  }
  const cmd = "it-engine squad export harness/specs/squads/" + filename;
  if (typeof _copyTextFallback === "function") _copyTextFallback(cmd);
  _ctrlMsg("sqHtml", "squad-out", '<div class="action-out ok">Copiado CLI: <b>' + escHtml(cmd) + '</b></div>');
}

function renderCompanySquadsHtml() {
  const co = (STATE && STATE.company) || {};
  const label = co.configured && co.name ? co.name : "Sin configurar";
  const sqBtns = [["proposal", "Propuesta"], ["launch", "Lanzamiento"], ["incident", "Incidente"], ["audit-client", "Auditoria"], ["rfp", "RFP"], ["redteam", "Red Team"]].map(([id, lbl]) =>
    `<button class="tb-btn" onclick="dispatchCompanySquad('${id}')">${lbl}</button>`
  ).join("");
  const sqOut = (typeof _UI_CACHE !== "undefined" && _UI_CACHE.sqHtml) || "";
  const coOut = (typeof _UI_CACHE !== "undefined" && _UI_CACHE.coHtml) || "";
  const delivs = Array.isArray(co.deliverables) ? co.deliverables.slice(0, 4).map(d =>
    `<div style="display:flex;justify-content:space-between;align-items:center;gap:4px;font-size:10px;padding:2px 0;border-top:1px solid #EFE9DC;"><span style="cursor:pointer;flex:1;" onclick="previewOfficeArtifact('${escHtml(d.artifact)}')">${escHtml(d.name)}</span><button class="tb-btn" style="padding:1px 5px;font-size:9px;" onclick="previewOfficeArtifact('${escHtml(d.artifact)}')">Leer</button><button class="tb-btn" style="padding:1px 5px;font-size:9px;" onclick="exportOfficeSquadPdf('${escHtml(d.name)}')">PDF</button></div>`
  ).join("") : "";
  const depts = Array.isArray(co.dept_health) ? co.dept_health.filter(d => d.total > 0).map(d => `<span class="chip">${escHtml(String(d.label || d.id).slice(0, 14))} ${d.active}/${d.total}</span>`).join(" ") : "";
  const ar = (STATE && STATE.active_run) || null;
  const runBar = ar ? `<div style="margin-top:5px;padding:4px 6px;border:1px solid #D6CCB8;border-radius:6px;background:#FAF6EE;font-size:9.5px;display:flex;justify-content:space-between;align-items:center;gap:4px;"><span><b>${escHtml(ar.run_id)}</b> · ${escHtml(ar.status)} (${ar.done}/${ar.total})</span>${ar.pending_approvals ? `<span class="chip">APR:${ar.pending_approvals}</span>` : ""}</div>` : "";
  return `<div class="card"><div class="card-title">CEO · Squads Empresa TI</div><div style="font-size:10px;color:#6F5A45;margin-bottom:4px;">Empresa: <b>${escHtml(label)}</b></div><div style="display:flex;gap:4px;margin-bottom:4px;"><input id="co-name-in" class="input-sm" style="padding:3px 6px;font-size:10px;" placeholder="Tu empresa TI" value="${escHtml(co.name || "")}" /><input id="co-stack-in" class="input-sm" style="padding:3px 6px;font-size:10px;" placeholder="Stack (ej. Python,React)" value="${escHtml(co.stack || "")}" /><button class="tb-btn" onclick="saveOfficeCompany()">OK</button></div><div id="co-out">${coOut}</div><input id="squad-target-in" class="input-sm" style="padding:3px 6px;font-size:10px;margin:4px 0 5px;" placeholder="cliente/proyecto/incidente (ej. acme)" /><div class="action-row">${sqBtns}</div><div id="squad-out">${sqOut}</div>${runBar}${delivs ? `<div style="margin-top:5px;">${delivs}</div>` : ""}${depts ? `<div style="display:flex;flex-wrap:wrap;gap:3px;margin-top:6px;">${depts}</div>` : ""}</div>`;
}
