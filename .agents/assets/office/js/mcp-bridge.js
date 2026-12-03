let _MCP_NEXT_ID = 1;
let _MCP_READY = false;
let _MCP_INFLIGHT = false;
let _POLL_INFLIGHT = false;
let _MCP_LAST_INIT = 0;
const _MCP_PENDING = {};

function _postToHost(msg) {
  if (!window.parent || window.parent === window) return;
  try { window.parent.postMessage(msg, "*"); } catch (_) {}
}

function mcpCallTool(name, args) {
  return new Promise((resolve, reject) => {
    const id = _MCP_NEXT_ID++;
    const timer = setTimeout(() => {
      delete _MCP_PENDING[id];
      reject(new Error("MCP timeout"));
    }, 4500);
    _MCP_PENDING[id] = { resolve, reject, timer };
    _postToHost({ jsonrpc: "2.0", id: id, method: "tools/call", params: { name: name, arguments: args || {} } });
  });
}

function applyIncomingState(nextState, modeTag) {
  if (!nextState || typeof nextState !== "object") return;
  STATE = mergeStateDefaults(nextState);
  TRANSPORT_MODE = modeTag || TRANSPORT_MODE;
  LAST_LIVE_SYNC_MS = Date.now();
  if (typeof syncRuntimeAgents === "function") syncRuntimeAgents();
  if (typeof updateTopHud === "function") updateTopHud();
  if (typeof renderLiveBanner === "function") renderLiveBanner();
  if (typeof renderDrawer === "function") renderDrawer();
  if (typeof renderFlowView === "function" && VIEW_MODE === "flow") renderFlowView();
}

function initMcpBridge() {
  const isHttp = window.location.protocol && window.location.protocol.startsWith("http");
  if (isHttp) {
    TRANSPORT_MODE = "http";
    return;
  }
  if (!window.parent || window.parent === window) return;
  _MCP_LAST_INIT = Date.now();

  const initId = _MCP_NEXT_ID++;
  _MCP_PENDING[initId] = {
    resolve: () => {
      _MCP_READY = true;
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
      appInfo: { name: "IT Engine Office", version: "4.6.0" },
      appCapabilities: {}
    }
  });
}

function pollLiveStateNow() {
  if (_POLL_INFLIGHT) return;
  const isHttp = window.location.protocol && window.location.protocol.startsWith("http");
  if (isHttp) {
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
    const nextState = msg.params.structuredContent || msg.params.state;
    if (nextState) applyIncomingState(nextState, "mcp");
    return;
  }
  if (msg.method === "ui/notifications/host-context-changed" && msg.params && msg.params.theme) {
    if (msg.params.theme === "dark" && CURRENT_THEME === "day" && typeof setTheme === "function") setTheme("night");
  }
});

initMcpBridge();
setInterval(pollLiveStateNow, 1500);
