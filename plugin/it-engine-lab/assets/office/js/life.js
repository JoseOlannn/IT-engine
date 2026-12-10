const AGENTS_RUNTIME = {};

function _isLiveFresh() {
  const live = STATE.live || {};
  return (live.status === "running" || live.status === "thinking") && Number(live.stale_seconds || 0) < 90;
}
function _isLiveRecent() {
  const live = STATE.live || {};
  return live.status === "idle" && Boolean(live.last_agent) && Number(live.stale_seconds || 999) < 45;
}

function exitToCorridor(x, z) {
  if (z < 4.2 && x >= 8.9) {
    const si = Math.min(3, Math.max(0, Math.floor((x - 8.9) / 3.1)));
    const doorX = +(9.0 + si * 3.1 + 2.72).toFixed(2);
    return { pts: [{x: doorX, z: Math.max(z, 3.05)}, {x: doorX, z: 4.58}], hub: si === 0 ? "NW" : "NE" };
  }
  if (x < 8.6 && z < 8.8) {
    const aisleZ = z < 3.4 ? 3.35 : (z < 6.0 ? 5.85 : 8.35);
    return { pts: [{x: x, z: aisleZ}, {x: 8.70, z: aisleZ}], hub: aisleZ < 6.0 ? "NW" : "SW" };
  }
  if (x < 8.6 && z >= 8.8 && z < 12.2) return { pts: [{x: x, z: 11.75}, {x: 8.70, z: 11.75}], hub: "SW" };
  if (x < 8.6 && z >= 12.2) {
    const aisleZ = z < 14.0 ? 13.85 : 15.30;
    return { pts: [{x: x, z: aisleZ}, {x: 8.70, z: aisleZ}], hub: "SW" };
  }
  if (x >= 8.9 && x <= 12.5 && z >= 4.9 && z <= 8.75) {
    const side = x < 10.7 ? "SW" : "SE";
    return { pts: [{x: x, z: 8.78}, {x: side === "SW" ? 8.70 : 12.68, z: 9.08}], hub: side };
  }
  if (x >= 12.5 && z >= 4.2 && z < 9.15) {
    return { pts: [{x: x, z: z < 6.8 ? 4.58 : 9.08}], hub: z < 6.8 ? "NE" : "SE" };
  }
  if (x >= 18.4 && z >= 9.15) return { pts: [{x: 18.42, z: z}, {x: 18.42, z: 9.08}], hub: "SE" };
  const labAisle = z < 11.4 ? 9.15 : (z < 13.4 ? 11.35 : (z < 14.9 ? 13.35 : 15.25));
  return { pts: [{x: x, z: labAisle}, {x: 8.70, z: labAisle}], hub: "SW" };
}

function planPath(x1, z1, x2, z2) {
  if (Math.hypot(x2 - x1, z2 - z1) < 0.25) return [{x: x2, z: z2}];
  const a = exitToCorridor(x1, z1), b = exitToCorridor(x2, z2);
  const hubs = { NW:{x:8.70,z:4.58}, NE:{x:12.68,z:4.58}, SW:{x:8.70,z:9.08}, SE:{x:12.68,z:9.08} };
  const route = [];
  const pushPt = pt => {
    const last = route[route.length - 1];
    if (!last || Math.hypot(pt.x - last.x, pt.z - last.z) > 0.08) route.push(pt);
  };
  a.pts.forEach(pushPt);
  if (a.hub === "NE" && b.hub === "SW") pushPt(hubs.NW);
  else if (a.hub === "SW" && b.hub === "NE") pushPt(hubs.SE);
  else if (a.hub === "NW" && b.hub === "SE") pushPt(hubs.SW);
  else if (a.hub === "SE" && b.hub === "NW") pushPt(hubs.NE);
  pushPt(hubs[a.hub]);
  if (a.hub !== b.hub) pushPt(hubs[b.hub]);
  b.pts.slice().reverse().forEach(pushPt);
  pushPt({x: x2, z: z2});
  return route;
}

function setAgentTarget(rt, tx, tz, mode) {
  rt.mode = mode;
  rt.targetX = tx;
  rt.targetZ = tz;
  rt.path = planPath(rt.curX, rt.curZ, tx, tz);
}

function _pickAmbientSpot(s, idx) {
  const seat = SEAT_SPOTS[s.id] || {x: 10, z: 7};
  const roll = Math.random();
  if (roll < 0.65) return { x: seat.x, z: seat.z, mode: "desk" };
  if (roll < 0.74) { const c = ACTIVITY_SPOTS.coffee[idx % ACTIVITY_SPOTS.coffee.length]; return { x: c.x, z: c.z, mode: "coffee" }; }
  if (roll < 0.81) { const m = ACTIVITY_SPOTS.meeting[idx % ACTIVITY_SPOTS.meeting.length]; return { x: m.x, z: m.z, mode: "meeting" }; }
  if (roll < 0.86) { const l = ACTIVITY_SPOTS.lounge[idx % ACTIVITY_SPOTS.lounge.length]; return { x: l.x, z: l.z, mode: "lounge" }; }
  if (roll < 0.90 && s.room === "wood-cowork") { const w = ACTIVITY_SPOTS.whiteboard[idx % ACTIVITY_SPOTS.whiteboard.length]; return { x: w.x, z: w.z, mode: "whiteboard" }; }
  if (roll < 0.93 && s.room === "purple-lab") { const r = ACTIVITY_SPOTS.racks[idx % ACTIVITY_SPOTS.racks.length]; return { x: r.x, z: r.z, mode: "racks" }; }
  if (roll < 0.97) { const ch = ACTIVITY_SPOTS.chat[idx % ACTIVITY_SPOTS.chat.length]; return { x: idx % 2 === 0 ? ch.x : ch.partnerX, z: idx % 2 === 0 ? ch.z : ch.partnerZ, mode: "chat" }; }
  const g = ACTIVITY_SPOTS.garden[idx % ACTIVITY_SPOTS.garden.length];
  return { x: g.x, z: g.z, mode: "garden" };
}

function _modeActivityLabel(mode, s) {
  if (mode === "coffee") return "Cafe & pausa activa";
  if (mode === "meeting") return "Revisando KPIs en TV";
  if (mode === "whiteboard") return "Bocetando en pizarra";
  if (mode === "racks") return "Checando servidores";
  if (mode === "chat") return "Sincronizando con equipo";
  if (mode === "lounge") return "Leyendo specs";
  if (mode === "garden") return "Despejando ideas en patio";
  return s.last_action || (s.quips && s.quips[0]) || s.duty;
}

function syncRuntimeAgents() {
  const curPhase = Number(STATE.project?.phase || 1);
  const live = STATE.live || {};
  const liveFresh = _isLiveFresh();
  const liveRecent = !liveFresh && _isLiveRecent();
  const recentAudit = (STATE.audit || []).slice(0, 6).map(a => a.type || a.tool || "");
  const activeId = liveFresh ? (live.active_agent || "orquestador") : "";
  const recentId = liveRecent ? (live.last_agent || "") : "";
  const callerId = liveFresh ? (live.caller || "") : "";
  const calleeId = liveFresh ? (live.callee || "") : "";

  STATE.staff.forEach((s, idx) => {
    const seat = SEAT_SPOTS[s.id] || {x: 10, z: 7};
    if (!AGENTS_RUNTIME[s.id]) {
      const rtNew = {
        curX: seat.x, curZ: seat.z, targetX: seat.x, targetZ: seat.z, path: [],
        facingX: 0, facingZ: -1, workSeed: idx * 1.37,
        mode: "desk", nextSwitchAt: performance.now() + 2000 + (idx * 670) % 6000,
        bubbleText: s.last_action || (s.quips && s.quips[0]) || s.duty,
        quipIdx: 0, working: false, partnerId: "",
        liveModel: s.model || "Gemini 4 Neon", liveEffort: s.effort || "Medio"
      };
      if (idx % 4 === 1) {
        const pools = [ACTIVITY_SPOTS.coffee, ACTIVITY_SPOTS.meeting, ACTIVITY_SPOTS.whiteboard, ACTIVITY_SPOTS.racks, ACTIVITY_SPOTS.lounge, ACTIVITY_SPOTS.garden];
        const mNames = ["coffee", "meeting", "whiteboard", "racks", "lounge", "garden"];
        const k = Math.floor(idx / 4) % pools.length;
        const pt = pools[k][idx % pools[k].length];
        rtNew.bubbleText = _modeActivityLabel(mNames[k], s);
        setAgentTarget(rtNew, pt.x, pt.z, mNames[k]);
      }
      AGENTS_RUNTIME[s.id] = rtNew;
    }
    const rt = AGENTS_RUNTIME[s.id];
    rt.inPhase = Boolean(STATE.project?.is_protocol_active) && (s.phases || []).includes(curPhase);
    const isLastRecent = liveRecent && s.id === recentId;
    rt.hot = recentAudit.includes(s.id) || isLastRecent;
    const isCurrent = s.id === activeId || s.id === calleeId || s.id === callerId;
    rt.liveModel = (isCurrent && live.model_name) ? live.model_name : (isLastRecent && live.last_model ? live.last_model : (s.last_model || s.model || "Gemini 4 Neon"));
    rt.liveEffort = (isCurrent && live.effort_es) ? live.effort_es : (isLastRecent && live.last_effort_es ? live.last_effort_es : (s.effort || "Medio"));

    if (liveFresh && callerId && calleeId && callerId !== calleeId && s.id === callerId) {
      const targetSeat = SEAT_SPOTS[calleeId] || seat;
      const hx = targetSeat.x - 0.55, hz = targetSeat.z + 0.58;
      rt.working = true; rt.partnerId = calleeId;
      if (Math.hypot(hx - rt.targetX, hz - rt.targetZ) > 0.15) setAgentTarget(rt, hx, hz, "handoff");
      rt.bubbleText = live.active_summary || ("Consultando a " + calleeId);
    } else if (liveFresh && (s.id === calleeId || s.id === activeId)) {
      rt.working = true; rt.partnerId = callerId && callerId !== s.id ? callerId : "";
      if (Math.hypot(seat.x - rt.targetX, seat.z - rt.targetZ) > 0.15) setAgentTarget(rt, seat.x, seat.z, "desk");
      rt.bubbleText = (live.active_tool && live.active_tool !== "prompt" ? live.active_summary : "") || live.current_focus || live.active_summary || s.last_action || s.duty;
    } else {
      const wasWorking = rt.working;
      rt.working = false; rt.partnerId = "";
      if (isLastRecent && live.last_summary) rt.bubbleText = live.last_summary;
      if (wasWorking) rt.nextSwitchAt = performance.now() + 900;
    }
  });

  const followTarget = calleeId || (activeId && activeId !== "orquestador" ? activeId : "");
  if (typeof AUTO_FOLLOW !== "undefined" && AUTO_FOLLOW && liveFresh && live.status === "running" && followTarget && VIEW_MODE === "studio" && typeof focusRoom === "function") {
    const targetObj = STATE.staff.find(x => x.id === followTarget);
    const rm = targetObj ? targetObj.room : "";
    const roomKey = rm.startsWith("suite") ? "suites" : (rm === "wood-cowork" ? "cowork" : (rm === "ai-hub" ? "ai-hub" : (rm === "business-hub" ? "business" : (rm === "purple-lab" ? "purple-lab" : (rm ? "garden" : "")))));
    if (roomKey && roomKey !== LAST_AUTO_ROOM) { LAST_AUTO_ROOM = roomKey; focusRoom(roomKey); }
  }
}

function stepLife(nowMs, dt) {
  if (nowMs - LAST_SPEAKER_SWAP > 4500) {
    LAST_SPEAKER_SWAP = nowMs;
    const activePool = STATE.staff.filter(s => { const r = AGENTS_RUNTIME[s.id]; return r && (r.working || r.hot || r.inPhase); }).map(s => s.id);
    const pool = activePool.length >= 1 ? activePool : STATE.staff.map(s => s.id);
    const i1 = Math.floor(Math.random() * pool.length);
    ROTATING_SPEAKERS = [pool[i1]];
  }

  STATE.staff.forEach((s, idx) => {
    const rt = AGENTS_RUNTIME[s.id];
    if (!rt) return;
    if (!rt.working && nowMs >= rt.nextSwitchAt) {
      rt.nextSwitchAt = nowMs + 4200 + Math.random() * 5800;
      const quips = s.quips && s.quips.length ? s.quips : [s.duty];
      rt.quipIdx = (rt.quipIdx + 1) % quips.length;
      rt.bubbleText = s.last_action || quips[rt.quipIdx];
      const sp = _pickAmbientSpot(s, idx);
      rt.bubbleText = sp.mode === "desk" ? (s.last_action || quips[rt.quipIdx]) : _modeActivityLabel(sp.mode, s);
      setAgentTarget(rt, sp.x, sp.z, sp.mode);
    }

    const wp = rt.path && rt.path.length ? rt.path[0] : { x: rt.targetX, z: rt.targetZ };
    const dx = wp.x - rt.curX, dz = wp.z - rt.curZ, dist = Math.hypot(dx, dz);
    if (dist > 0.03) {
      const step = Math.min(dist, dt * (rt.working ? 3.5 : 2.3));
      rt.facingX = dx / dist; rt.facingZ = dz / dist;
      rt.curX += rt.facingX * step; rt.curZ += rt.facingZ * step;
      if (rt.path && rt.path.length && Math.hypot(wp.x - rt.curX, wp.z - rt.curZ) <= 0.05) rt.path.shift();
    } else if (rt.path && rt.path.length) {
      rt.path.shift();
    } else {
      rt.facingX = 0; rt.facingZ = -1;
    }
  });
}
