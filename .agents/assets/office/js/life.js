const AGENTS_RUNTIME = {};

function _isLiveFresh() {
  const live = STATE.live || {};
  return (live.status === "running" || live.status === "thinking") && Number(live.stale_seconds || 0) < 90;
}

function syncRuntimeAgents() {
  const curPhase = Number(STATE.project?.phase || 1);
  const live = STATE.live || {};
  const liveFresh = _isLiveFresh();
  const recentAudit = (STATE.audit || []).slice(0, 6).map(a => a.type || a.tool || "");
  const activeId = liveFresh ? (live.active_agent || "orquestador") : "";
  const callerId = liveFresh ? (live.caller || "") : "";
  const calleeId = liveFresh ? (live.callee || "") : "";

  STATE.staff.forEach((s, idx) => {
    const seat = SEAT_SPOTS[s.id] || {x: 10, z: 7};
    if (!AGENTS_RUNTIME[s.id]) {
      AGENTS_RUNTIME[s.id] = {
        curX: seat.x, curZ: seat.z, targetX: seat.x, targetZ: seat.z,
        mode: "desk", nextSwitchAt: performance.now() + 2000 + (idx * 670) % 6000,
        bubbleText: s.last_action || (s.quips && s.quips[0]) || s.duty,
        quipIdx: 0, working: false, partnerId: "",
        liveModel: s.model || "Gemini 4 Neon", liveEffort: s.effort || "Medio"
      };
    }
    const rt = AGENTS_RUNTIME[s.id];
    rt.inPhase = Boolean(STATE.project?.is_protocol_active) && (s.phases || []).includes(curPhase);
    rt.hot = recentAudit.includes(s.id);
    const isCurrent = s.id === activeId || s.id === calleeId || s.id === callerId;
    rt.liveModel = (isCurrent && live.model_name) ? live.model_name : (s.last_model || s.model || "Gemini 4 Neon");
    rt.liveEffort = (isCurrent && live.effort_es) ? live.effort_es : (s.effort || "Medio");

    if (liveFresh && callerId && calleeId && callerId !== calleeId && s.id === callerId) {
      const targetSeat = SEAT_SPOTS[calleeId] || seat;
      rt.working = true;
      rt.mode = "handoff";
      rt.partnerId = calleeId;
      rt.targetX = targetSeat.x - 0.78;
      rt.targetZ = targetSeat.z + 0.52;
      rt.bubbleText = live.active_summary || ("Consultando a " + calleeId);
    } else if (liveFresh && (s.id === calleeId || s.id === activeId)) {
      rt.working = true;
      rt.mode = "desk";
      rt.partnerId = callerId && callerId !== s.id ? callerId : "";
      rt.targetX = seat.x;
      rt.targetZ = seat.z;
      rt.bubbleText = live.active_summary || live.current_focus || s.last_action || s.duty;
    } else {
      const wasWorking = rt.working;
      rt.working = false;
      rt.partnerId = "";
      if (wasWorking) rt.nextSwitchAt = performance.now() + 900;
    }
  });

  if (typeof AUTO_FOLLOW !== "undefined" && AUTO_FOLLOW && liveFresh && VIEW_MODE === "studio" && typeof focusRoom === "function") {
    const targetObj = STATE.staff.find(x => x.id === (calleeId || activeId));
    const rm = targetObj ? targetObj.room : "";
    const roomKey = rm.startsWith("suite") ? "suites" : (rm === "wood-cowork" ? "cowork" : (rm === "ai-hub" ? "ai-hub" : (rm === "business-hub" ? "business" : (rm === "purple-lab" ? "purple-lab" : (rm ? "garden" : "")))));
    if (roomKey && roomKey !== LAST_AUTO_ROOM) {
      LAST_AUTO_ROOM = roomKey;
      focusRoom(roomKey);
    }
  }
}

function stepLife(nowMs, dt) {
  if (nowMs - LAST_SPEAKER_SWAP > 4500) {
    LAST_SPEAKER_SWAP = nowMs;
    const activePool = STATE.staff.filter(s => {
      const rt = AGENTS_RUNTIME[s.id];
      return rt && (rt.working || rt.hot || rt.inPhase);
    }).map(s => s.id);
    const pool = activePool.length >= 2 ? activePool : STATE.staff.map(s => s.id);
    const i1 = Math.floor(Math.random() * pool.length);
    const i2 = (i1 + 1 + Math.floor(Math.random() * Math.max(1, pool.length - 1))) % pool.length;
    ROTATING_SPEAKERS = [pool[i1], pool[i2]];
  }

  STATE.staff.forEach((s, idx) => {
    const rt = AGENTS_RUNTIME[s.id];
    const seat = SEAT_SPOTS[s.id] || {x: 10, z: 7};
    if (!rt) return;

    if (!rt.working && nowMs >= rt.nextSwitchAt) {
      rt.nextSwitchAt = nowMs + 4200 + Math.random() * 5800;
      const quips = s.quips && s.quips.length ? s.quips : [s.duty];
      rt.quipIdx = (rt.quipIdx + 1) % quips.length;
      rt.bubbleText = s.last_action || quips[rt.quipIdx];

      const roll = Math.random();
      if (rt.inPhase && roll < 0.45) {
        rt.targetX = seat.x; rt.targetZ = seat.z; rt.mode = "desk";
      } else if (roll < 0.62) {
        const c = ACTIVITY_SPOTS.coffee[idx % ACTIVITY_SPOTS.coffee.length];
        rt.targetX = c.x; rt.targetZ = c.z; rt.mode = "coffee";
      } else if (roll < 0.72) {
        const l = ACTIVITY_SPOTS.lounge[idx % ACTIVITY_SPOTS.lounge.length];
        rt.targetX = l.x; rt.targetZ = l.z; rt.mode = "lounge";
      } else if (roll < 0.80 && s.room === "wood-cowork") {
        const wb = ACTIVITY_SPOTS.whiteboard[idx % ACTIVITY_SPOTS.whiteboard.length];
        rt.targetX = wb.x; rt.targetZ = wb.z; rt.mode = "whiteboard";
      } else if (roll < 0.84 && s.room === "purple-lab") {
        const rk = ACTIVITY_SPOTS.racks[idx % ACTIVITY_SPOTS.racks.length];
        rt.targetX = rk.x; rt.targetZ = rk.z; rt.mode = "racks";
      } else if (roll < 0.92) {
        const ch = ACTIVITY_SPOTS.chat[idx % ACTIVITY_SPOTS.chat.length];
        rt.targetX = (idx % 2 === 0 ? ch.x : ch.partnerX);
        rt.targetZ = (idx % 2 === 0 ? ch.z : ch.partnerZ);
        rt.mode = "chat";
      } else if (roll < 0.97) {
        const g = ACTIVITY_SPOTS.garden[idx % ACTIVITY_SPOTS.garden.length];
        rt.targetX = g.x; rt.targetZ = g.z; rt.mode = "garden";
      } else {
        rt.targetX = seat.x; rt.targetZ = seat.z; rt.mode = "desk";
      }
    }

    const dx = rt.targetX - rt.curX, dz = rt.targetZ - rt.curZ, dist = Math.hypot(dx, dz);
    if (dist > 0.02) {
      const speed = rt.working ? 3.4 : 2.2;
      const step = Math.min(dist, dt * speed);
      rt.curX += (dx / dist) * step;
      rt.curZ += (dz / dist) * step;
    }
  });
}

syncRuntimeAgents();
