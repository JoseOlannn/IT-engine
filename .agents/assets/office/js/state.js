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
  if (!s.metrics) s.metrics = {skills_count:43, subagents_count:15, roles_count:26, staff_count:42, policy_total:108, policy_deny:24, policy_ask:84, guard_blocks:0, guard_asks:0, commands_ok:0, agent_runs:0, unverified:false};
  if (!s.health) s.health = {hooks_alive:false, stale_seconds:999, last_event_ts:"", real_subagent_runs:0, route_counts:{T0:0,T1_fast:0,T1:0,T2:0,T3:0}, recent_routes:[]};
  if (!s.finops) s.finops = {roster_mix:{"Gemini 4 Hydrogen":3,"Gemini 4 Argon":5,"Gemini 4 Neon":18,"Gemini 4 Carbon":16}, model_mix:{}, real_model_runs:{}, test_log_bytes:0, saved_test_bytes:0, est_saved_tokens:0};
  if (!s.finops.real_model_runs) s.finops.real_model_runs = {};
  if (!Array.isArray(s.audit)) s.audit = [];
  if (!Array.isArray(s.activity_feed)) s.activity_feed = [];
  if (!Array.isArray(s.tasks)) s.tasks = [];
  if (!Array.isArray(s.artifacts)) s.artifacts = [];
  return s;
}

STATE = mergeStateDefaults(STATE);
