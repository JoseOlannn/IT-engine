let _MCP_NEXT_ID = 1;
let _MCP_READY = false;
let _MCP_INFLIGHT = false;
let _POLL_INFLIGHT = false;
let _MCP_LAST_INIT = 0;
let _MCP_HOST_CAPS = {};
const _MCP_PENDING = {};

function _postToHost(msg) {
  if (!window.parent || window.parent === window) return;
  try { window.parent.postMessage(msg, "*"); } catch (_) {}
}

function _mcpRequest(method, params) {
  return new Promise((resolve, reject) => {
    const id = _MCP_NEXT_ID++;
    const timer = setTimeout(() => { delete _MCP_PENDING[id]; reject(new Error("MCP timeout")); }, 4500);
    _MCP_PENDING[id] = { resolve, reject, timer };
    _postToHost({ jsonrpc: "2.0", id: id, method: method, params: params || {} });
  });
}

const _MCP_DISPATCH = {
  open_virtual_office: ["office_view", "open"],
  office_read_artifact: ["office_view", "read_artifact"],
  office_copy_text: ["office_view", "copy_text"],
  office_get_state: ["office_state", "get_state"],
  office_select_workspace: ["office_state", "select_workspace"],
  office_switch_project: ["office_state", "switch_project"],
  office_set_mode: ["office_state", "set_mode"],
  office_set_hook_profile: ["office_state", "set_hook_profile"],
  office_set_company: ["office_state", "set_company"],
  office_generate_handoff: ["office_action", "generate_handoff"],
  office_export_report: ["office_action", "export_report"],
  office_checkpoint: ["office_action", "checkpoint"],
  office_manage_instincts: ["office_action", "manage_instincts"],
  office_run_squad: ["office_action", "run_squad"],
  office_run_doctor: ["office_audit", "run_doctor"],
  office_run_gate_check: ["office_audit", "run_gate_check"],
  office_token_audit: ["office_audit", "token_audit"],
  office_test_guard: ["office_audit", "test_guard"],
  office_run_audit: ["office_audit", "run_audit"],
  office_detect_runtimes: ["office_audit", "detect_runtimes"],
};

function mcpCallTool(name, args) {
  const mapped = _MCP_DISPATCH[name];
  if (mapped) return _mcpRequest("tools/call", { name: mapped[0], arguments: Object.assign({ op: mapped[1] }, args || {}) });
  return _mcpRequest("tools/call", { name: name, arguments: args || {} });
}
function mcpSendMessage(text) { return _mcpRequest("ui/message", { role: "user", content: [{ type: "text", text: String(text || "") }] }); }
function mcpOpenWorkspaceFile(fileUri) { return _mcpRequest("com.google.antigravity/toggle-aux-pane", { tabType: "fileView", uri: String(fileUri || "") }); }

let _SELECT_HOLD_UNTIL = 0;

function applyIncomingState(nextState, modeTag) {
  if (!nextState || typeof nextState !== "object") return;
  STATE = mergeStateDefaults(nextState);
  TRANSPORT_MODE = modeTag || TRANSPORT_MODE;
  LAST_LIVE_SYNC_MS = Date.now();
  if (typeof syncRuntimeAgents === "function") syncRuntimeAgents();
  if (typeof updateTopHud === "function") updateTopHud();
  if (typeof renderLiveBanner === "function") renderLiveBanner();
  const actEl = document.activeElement;
  const insEl = document.getElementById("inspector");
  const typingInInspector = Boolean(
    Date.now() < _SELECT_HOLD_UNTIL ||
    (actEl && insEl && insEl.contains(actEl) && (actEl.tagName === "INPUT" || actEl.tagName === "TEXTAREA" || actEl.tagName === "SELECT"))
  );
  if (typeof renderDrawer === "function" && !typingInInspector) renderDrawer();
  if (typeof renderFlowView === "function" && VIEW_MODE === "flow") renderFlowView();
}

function isStandaloneHttp() {
  return Boolean(window.location && window.location.protocol && window.location.protocol.startsWith("http") && (!window.parent || window.parent === window));
}

function initMcpBridge() {
  if (isStandaloneHttp()) {
    TRANSPORT_MODE = "http";
    return;
  }
  if (!window.parent || window.parent === window) return;
  _MCP_LAST_INIT = Date.now();

  const initId = _MCP_NEXT_ID++;
  _MCP_PENDING[initId] = {
    resolve: res => {
      _MCP_READY = true;
      _MCP_HOST_CAPS = (res && res.hostCapabilities) || {};
      TRANSPORT_MODE = "mcp";
      _postToHost({ jsonrpc: "2.0", method: "ui/notifications/initialized", params: {} });
      pollLiveStateNow();
    },
    reject: () => {},
    timer: setTimeout(() => { delete _MCP_PENDING[initId]; }, 4000)
  };
  _postToHost({
    jsonrpc: "2.0",
    id: initId,
    method: "ui/initialize",
    params: {
      protocolVersion: "2026-01-26",
      appInfo: { name: "IT Engine Office", version: "8.2.0" },
      appCapabilities: {}
    }
  });
}

function pollLiveStateNow() {
  if (_POLL_INFLIGHT) return;
  if (isStandaloneHttp()) {
    _POLL_INFLIGHT = true;
    fetch("/api/state", { cache: "no-store" })
      .then(r => r.ok ? r.json() : null)
      .then(data => { if (data) applyIncomingState(data, "http"); })
      .catch(() => {})
      .finally(() => { _POLL_INFLIGHT = false; });
    return;
  }
  if (!_MCP_READY && window.parent && window.parent !== window && Date.now() - _MCP_LAST_INIT > 6000) {
    initMcpBridge();
    return;
  }
  if (_MCP_READY && !_MCP_INFLIGHT) {
    _POLL_INFLIGHT = true;
    _MCP_INFLIGHT = true;
    mcpCallTool("office_get_state", {})
      .then(res => {
        const next = (res && (res.structuredContent || res.state)) || null;
        if (next) applyIncomingState(next, "mcp");
      })
      .catch(() => {})
      .finally(() => { _POLL_INFLIGHT = false; _MCP_INFLIGHT = false; });
  }
}

window.addEventListener("message", ev => {
  const msg = ev.data;
  if (!msg || typeof msg !== "object") return;
  if (msg.id != null && _MCP_PENDING[msg.id]) {
    const p = _MCP_PENDING[msg.id];
    delete _MCP_PENDING[msg.id];
    clearTimeout(p.timer);
    if (msg.error) p.reject(msg.error);
    else p.resolve(msg.result);
    return;
  }
  if (msg.id != null && msg.method === "ping") {
    _postToHost({ jsonrpc: "2.0", id: msg.id, result: {} });
    return;
  }
  if ((msg.method === "ui/notifications/tool-result" || msg.method === "ui/notifications/tool-input") && msg.params) {
    _MCP_READY = true;
    const nextState = msg.params.structuredContent || (msg.params.result && msg.params.result.structuredContent) || msg.params.state;
    if (nextState) applyIncomingState(nextState, "mcp");
    return;
  }
  if (msg.method === "ui/notifications/host-context-changed" && msg.params && msg.params.theme) {
    if (msg.params.theme === "dark" && CURRENT_THEME === "day" && typeof setTheme === "function") setTheme("night");
  }
});
