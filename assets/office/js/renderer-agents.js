function pushAccessory(hx, hy, bx, torsoTop, sc, staff) {
  const acc = staff.accessory;
  if (acc === "crown") {
    ctx.fillStyle = "#d97706"; ctx.beginPath();
    ctx.moveTo(hx - 4.5 * sc, hy - 6.5 * sc); ctx.lineTo(hx - 3.5 * sc, hy - 11 * sc); ctx.lineTo(hx, hy - 12 * sc); ctx.lineTo(hx + 3.5 * sc, hy - 11 * sc); ctx.lineTo(hx + 4.5 * sc, hy - 6.5 * sc); ctx.closePath(); ctx.fill();
  } else if (acc === "headphones") {
    ctx.strokeStyle = "#3B2818"; ctx.lineWidth = 1.6 * sc; ctx.beginPath(); ctx.arc(hx, hy - 1 * sc, 6.9 * sc, Math.PI, 0); ctx.stroke();
    ctx.fillStyle = "#4A7C3A"; ctx.fillRect(hx - 7.5 * sc, hy - 2 * sc, 2.2 * sc, 4 * sc); ctx.fillRect(hx + 5.3 * sc, hy - 2 * sc, 2.2 * sc, 4 * sc);
  } else if (acc === "glasses") {
    ctx.strokeStyle = "#3B2818"; ctx.lineWidth = 1.1 * sc; ctx.strokeRect(hx - 3.8 * sc, hy - 1.4 * sc, 3.2 * sc, 2.4 * sc); ctx.strokeRect(hx + 0.6 * sc, hy - 1.4 * sc, 3.2 * sc, 2.4 * sc);
  } else if (acc === "visor") {
    ctx.fillStyle = "rgba(91,156,230,0.84)"; roundRectPath(ctx, hx - 4.5 * sc, hy - 2.0 * sc, 9 * sc, 3.0 * sc, 1.4 * sc); ctx.fill();
  } else if (acc === "cap") {
    ctx.fillStyle = staff.shirt || "#5C432C"; ctx.beginPath(); ctx.arc(hx, hy - 2.5 * sc, 6.5 * sc, Math.PI, 0); ctx.fill(); ctx.fillRect(hx - 1 * sc, hy - 3.6 * sc, 8.2 * sc, 2 * sc);
  } else if (acc === "badge") {
    ctx.fillStyle = "#EE921D"; ctx.fillRect(bx + 2 * sc, torsoTop + 3.5 * sc, 3 * sc, 3.6 * sc);
  } else if (acc === "magnifier") {
    ctx.strokeStyle = "#5C432C"; ctx.lineWidth = 1.4 * sc; ctx.beginPath(); ctx.arc(bx + 9 * sc, torsoTop + 5 * sc, 3 * sc, 0, Math.PI * 2); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(bx + 11 * sc, torsoTop + 7 * sc); ctx.lineTo(bx + 13 * sc, torsoTop + 10 * sc); ctx.stroke();
  } else if (acc === "bolt") {
    ctx.fillStyle = "#EE921D"; ctx.beginPath();
    ctx.moveTo(hx + 4 * sc, hy - 11 * sc); ctx.lineTo(hx + 1 * sc, hy - 7 * sc); ctx.lineTo(hx + 4 * sc, hy - 7 * sc); ctx.lineTo(hx + 1 * sc, hy - 3 * sc); ctx.closePath(); ctx.fill();
  } else if (acc === "sparkles") {
    ctx.fillStyle = "#5A9446"; ctx.beginPath(); ctx.arc(hx - 6 * sc, hy - 9 * sc, 1.9 * sc, 0, Math.PI * 2); ctx.arc(hx + 6 * sc, hy - 10 * sc, 1.6 * sc, 0, Math.PI * 2); ctx.fill();
  } else if (acc === "db") {
    ctx.fillStyle = "#3B2818"; ctx.fillRect(bx + 7 * sc, torsoTop + 5 * sc, 5 * sc, 6 * sc);
    ctx.fillStyle = "#F6CE55"; ctx.fillRect(bx + 7 * sc, torsoTop + 6.5 * sc, 5 * sc, 1.2 * sc); ctx.fillRect(bx + 7 * sc, torsoTop + 9 * sc, 5 * sc, 1.2 * sc);
  } else if (acc === "megaphone") {
    ctx.fillStyle = "#B4690E"; ctx.beginPath(); ctx.moveTo(bx + 7 * sc, torsoTop + 6 * sc); ctx.lineTo(bx + 13 * sc, torsoTop + 4 * sc); ctx.lineTo(bx + 13 * sc, torsoTop + 9 * sc); ctx.closePath(); ctx.fill();
  }
}

function drawHandoffBeams(t, theme) {
  const live = STATE.live || {};
  if (!_isLiveFresh() || !live.caller || !live.callee || live.caller === live.callee) return;
  const rtA = AGENTS_RUNTIME[live.caller], rtB = AGENTS_RUNTIME[live.callee];
  if (!rtA || !rtB) return;
  const pA = isoProject(rtA.curX, 0.9, rtA.curZ), pB = isoProject(rtB.curX, 0.9, rtB.curZ);
  ctx.save();
  ctx.strokeStyle = theme.accent; ctx.lineWidth = 2.0;
  ctx.setLineDash([6, 4]); ctx.lineDashOffset = -t * 20;
  ctx.beginPath(); ctx.moveTo(pA.sx, pA.sy); ctx.lineTo(pB.sx, pB.sy); ctx.stroke();
  ctx.setLineDash([]);
  const mx = (pA.sx + pB.sx) * 0.5, my = (pA.sy + pB.sy) * 0.5 - 12;
  const shortMod = (MODEL_COLORS[live.model_name] || {}).short || live.model_name || "Carbon";
  const tag = shortMod + " (" + (live.effort_es || "Alto") + ") -> " + live.callee;
  ctx.font = "600 10px ui-sans-serif, system-ui, sans-serif";
  const tw = ctx.measureText(tag).width + 12;
  roundRectPath(ctx, mx - tw * 0.5, my - 8, tw, 16, 5);
  ctx.fillStyle = "#4A7C3A"; ctx.fill();
  ctx.fillStyle = "#FFFDF8"; ctx.textBaseline = "middle"; ctx.fillText(tag, mx - tw * 0.5 + 6, my);
  ctx.restore();
}

function pushPerson(drawList, staff, rt, t, theme) {
  drawList.push({
    depth: isoProject(rt.curX, 0, rt.curZ).depth + 0.12,
    draw: () => {
      const isSelected = SELECTED_ID === staff.id, isHovered = HOVER_ID === staff.id;
      const moving = (rt.path && rt.path.length > 0) || Math.hypot(rt.targetX - rt.curX, rt.targetZ - rt.curZ) > 0.06;
      const isWorking = Boolean(rt.working), seed = rt.workSeed || staff.name.length;
      const isRelevant = isWorking || isSelected || isHovered || rt.hot || rt.inPhase || staff.id === "orquestador";
      const dimIdle = typeof FOCUS_MODE !== "undefined" && FOCUS_MODE && !isRelevant;
      const isSeated = !moving && (rt.mode === "desk" || rt.mode === "lounge");
      const isTyping = isSeated && rt.mode === "desk" && (isWorking || Math.sin(t * 0.65 + seed) > -0.45);
      const bob = moving ? Math.abs(Math.sin(t * 10.5 + seed)) * 0.11 : (isTyping ? Math.sin(t * 6.2 + seed) * 0.022 : Math.sin(t * 2.0 + seed) * 0.012);
      const base = isoProject(rt.curX, isSeated ? 0.15 : 0.04, rt.curZ), head = isoProject(rt.curX, (isSeated ? 0.72 : 0.78) + bob, rt.curZ), sc = Math.max(0.58, CAM.zoom / 27);

      ctx.save();
      if (dimIdle) ctx.globalAlpha = 0.58;
      ctx.fillStyle = "rgba(59,40,24,0.20)";
      ctx.beginPath(); ctx.ellipse(base.sx, base.sy + 2 * sc, 9 * sc, 4.5 * sc, 0, 0, Math.PI * 2); ctx.fill();
      if (isWorking) {
        const pulse = 0.55 + 0.45 * Math.sin(t * 3.8);
        ctx.strokeStyle = rt.mode === "handoff" ? ("rgba(91,156,230," + pulse + ")") : ("rgba(90,148,70," + pulse + ")");
        ctx.lineWidth = 2.2;
        ctx.beginPath(); ctx.ellipse(base.sx, base.sy + 2 * sc, (11 + pulse * 2.5) * sc, (5.5 + pulse * 1.2) * sc, 0, 0, Math.PI * 2); ctx.stroke();
      }
      if (isSelected || isHovered) {
        ctx.strokeStyle = isSelected ? "#3E7EC7" : "#3B2818"; ctx.lineWidth = isSelected ? 2.4 : 1.5;
        ctx.beginPath(); ctx.ellipse(base.sx, base.sy + 2 * sc, 13.5 * sc, 6.8 * sc, 0, 0, Math.PI * 2); ctx.stroke();
      }

      const statusCol = rt.mode === "handoff" ? "#3E7EC7" : (isWorking ? "#4A7C3A" : (rt.mode === "coffee" || rt.mode === "whiteboard" || rt.mode === "meeting" || rt.mode === "racks" ? "#D97706" : (rt.mode === "lounge" || rt.mode === "chat" ? "#6F5A45" : "#5C432C")));
      ctx.strokeStyle = "#3B2818"; ctx.lineWidth = 3.1 * sc; ctx.lineCap = "round";
      if (isSeated) {
        [-1, 1].forEach(side => {
          ctx.beginPath(); ctx.moveTo(base.sx + side * 2.5 * sc, base.sy - 2 * sc);
          ctx.lineTo(base.sx + side * 3.2 * sc, base.sy + 0.5 * sc); ctx.lineTo(base.sx + side * 3.2 * sc, base.sy + 4.8 * sc); ctx.stroke();
        });
      } else {
        const legSwing = moving ? Math.sin(t * 10.5 + seed) * 5.2 * sc : 0;
        ctx.beginPath(); ctx.moveTo(base.sx - 2.5 * sc, base.sy - 6 * sc); ctx.lineTo(base.sx - 2.5 * sc + legSwing, base.sy + 1 * sc); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(base.sx + 2.5 * sc, base.sy - 6 * sc); ctx.lineTo(base.sx + 2.5 * sc - legSwing, base.sy + 1 * sc); ctx.stroke();
      }

      const torsoTop = base.sy - (isSeated ? 14 : 17) * sc - bob * 16, torsoW = 12 * sc, torsoH = 11.5 * sc;
      roundRectPath(ctx, base.sx - torsoW * 0.5, torsoTop, torsoW, torsoH, 3.5 * sc);
      ctx.fillStyle = staff.shirt || "#3f3f46"; ctx.fill();
      ctx.strokeStyle = "#3B2818"; ctx.lineWidth = 1.1; ctx.stroke();
      ctx.fillStyle = "#FFFDF8"; ctx.fillRect(base.sx - 1.5 * sc, torsoTop + 1 * sc, 3 * sc, 4 * sc);

      ctx.strokeStyle = staff.shirt || "#3f3f46"; ctx.lineWidth = 2.5 * sc;
      if (isTyping) {
        const tap = Math.sin(t * (isWorking ? 18 : 11) + seed) * 2.2 * sc;
        ctx.beginPath(); ctx.moveTo(base.sx - 6 * sc, torsoTop + 3 * sc); ctx.lineTo(base.sx - 7 * sc, torsoTop + 7 * sc); ctx.lineTo(base.sx - 2.5 * sc, torsoTop + 5.5 * sc + tap); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(base.sx + 6 * sc, torsoTop + 3 * sc); ctx.lineTo(base.sx + 7 * sc, torsoTop + 7 * sc); ctx.lineTo(base.sx + 2.5 * sc, torsoTop + 5.5 * sc - tap); ctx.stroke();
      } else {
        const armSwing = moving ? Math.sin(t * 10.5 + seed) * 4.2 * sc : (rt.mode === "coffee" ? -3.0 * sc + Math.sin(t * 3 + seed) * 1.4 * sc : (rt.mode === "meeting" || rt.mode === "whiteboard" || rt.mode === "chat" ? Math.sin(t * 5 + seed) * 2.8 * sc : 0));
        ctx.beginPath(); ctx.moveTo(base.sx - 6 * sc, torsoTop + 3 * sc); ctx.lineTo(base.sx - 8.5 * sc, torsoTop + 9 * sc + armSwing); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(base.sx + 6 * sc, torsoTop + 3 * sc); ctx.lineTo(base.sx + 8.5 * sc, torsoTop + 9 * sc - armSwing); ctx.stroke();
      }

      if (rt.mode === "coffee" && !moving) {
        const cupY = torsoTop + 4 * sc + Math.sin(t * 3.5 + seed) * 1.5 * sc;
        ctx.fillStyle = "#FFFDF8"; ctx.fillRect(base.sx + 7.5 * sc, cupY, 3.6 * sc, 4.2 * sc);
        ctx.fillStyle = "rgba(255,253,248,0.65)"; ctx.beginPath(); ctx.arc(base.sx + 9 * sc, cupY - 2.5 * sc - ((t * 4 + seed) % 3), 1.3 * sc, 0, Math.PI * 2); ctx.fill();
      } else if (rt.mode === "whiteboard" && !moving) {
        const wy = torsoTop - 1 * sc + Math.sin(t * 7 + seed) * 2.5 * sc;
        ctx.strokeStyle = "#3B2818"; ctx.lineWidth = 1.4 * sc; ctx.beginPath(); ctx.moveTo(base.sx + 6 * sc, torsoTop + 3 * sc); ctx.lineTo(base.sx + 10.5 * sc, wy); ctx.stroke();
        ctx.fillStyle = "#EE921D"; ctx.fillRect(base.sx + 10 * sc, wy - 1.5 * sc, 2.2 * sc, 3.2 * sc);
      } else if (rt.mode === "racks" && !moving) {
        ctx.fillStyle = "#1E344D"; ctx.fillRect(base.sx + 6.5 * sc, torsoTop + 4 * sc, 5 * sc, 6.2 * sc);
        ctx.fillStyle = Math.sin(t * 5 + seed) > 0 ? "#5B9CE6" : "#7EC068"; ctx.fillRect(base.sx + 7.3 * sc, torsoTop + 5 * sc, 3.4 * sc, 4 * sc);
      } else if ((rt.mode === "chat" || rt.mode === "meeting") && !moving) {
        const dotShift = Math.floor(t * 3 + seed) % 3;
        for (let di = 0; di < 3; di++) { ctx.fillStyle = di === dotShift ? "#4A7C3A" : "#C7B89E"; ctx.beginPath(); ctx.arc(head.sx + (di - 1) * 3.2 * sc, head.sy - 10 * sc, 1.3 * sc, 0, Math.PI * 2); ctx.fill(); }
      } else if (isTyping && Math.sin(t * 4.5 + seed) > 0.1) {
        ctx.fillStyle = isWorking ? "#7EC068" : "#F6CE55"; ctx.beginPath(); ctx.arc(base.sx + (Math.sin(t * 9 + seed) * 3) * sc, torsoTop + 2 * sc, 1.4 * sc, 0, Math.PI * 2); ctx.fill();
      } else if (staff.accessory === "tablet" || staff.accessory === "clipboard") { ctx.fillStyle = staff.accessory === "tablet" ? "#4A7C3A" : "#B4690E"; ctx.fillRect(base.sx + 7 * sc, torsoTop + 5.5 * sc, 4.5 * sc, 5.5 * sc); }
      else if (staff.accessory === "shield") { ctx.fillStyle = "#9f1239"; ctx.beginPath(); ctx.arc(base.sx - 9 * sc, torsoTop + 8 * sc, 3.6 * sc, 0, Math.PI * 2); ctx.fill(); }

      const hx = head.sx, hy = head.sy, lookX = moving ? (rt.facingX || 0) * 1.1 * sc : (isTyping ? Math.sin(t * 2.1 + seed) * 0.7 * sc : 0);
      ctx.fillStyle = staff.skin || "#f1c27d"; ctx.beginPath(); ctx.arc(hx, hy, 6.2 * sc, 0, Math.PI * 2); ctx.fill();
      ctx.strokeStyle = "#3B2818"; ctx.lineWidth = 1; ctx.stroke();
      ctx.fillStyle = staff.hair || "#3B2818"; ctx.beginPath(); ctx.arc(hx, hy - 1.5 * sc, 6.3 * sc, Math.PI * 0.95, Math.PI * 2.05); ctx.fill();
      ctx.fillStyle = "#3B2818"; ctx.fillRect(hx - 2.3 * sc + lookX, hy - 0.5 * sc, 1.3 * sc, 1.6 * sc); ctx.fillRect(hx + 1.0 * sc + lookX, hy - 0.5 * sc, 1.3 * sc, 1.6 * sc);
      pushAccessory(hx, hy, base.sx, torsoTop, sc, staff);

      const labelTxt = staff.name + (staff.dispatches > 0 ? (" · " + staff.dispatches) : "");
      ctx.font = "700 " + Math.max(9, Math.round(10 * Math.min(sc, 1.15))) + "px ui-sans-serif, system-ui, sans-serif";
      const tw = ctx.measureText(labelTxt).width + 18, px = hx - tw * 0.5, py = hy - 23 * sc;
      const showLabel = isWorking || isSelected || isHovered || (typeof FOCUS_MODE !== "undefined" && !FOCUS_MODE && (rt.inPhase || rt.hot));
      if (showLabel) {
        roundRectPath(ctx, px, py, tw, 15, 6);
        ctx.fillStyle = isSelected ? "#4A7C3A" : theme.labelBg; ctx.fill();
        ctx.strokeStyle = "#3B2818"; ctx.lineWidth = 1.2; ctx.stroke();
        ctx.fillStyle = isSelected ? "#F6CE55" : statusCol; ctx.beginPath(); ctx.arc(px + 7.5, py + 7.5, 2.8, 0, Math.PI * 2); ctx.fill();
        ctx.fillStyle = isSelected ? "#FFFDF8" : theme.labelFg; ctx.textBaseline = "middle"; ctx.fillText(labelTxt, px + 13, py + 7.8);
      }

      if (isWorking || isSelected) {
        const mc = MODEL_COLORS[rt.liveModel] || MODEL_COLORS["Gemini 4 Neon"];
        const tagTxt = mc.short + " · " + (rt.liveEffort || "Medio");
        ctx.font = "700 8.5px ui-sans-serif, system-ui, sans-serif";
        const mw = ctx.measureText(tagTxt).width + 10, mx0 = hx - mw * 0.5, my0 = py + 16;
        roundRectPath(ctx, mx0, my0, mw, 12, 4);
        ctx.fillStyle = mc.bg; ctx.fill();
        ctx.fillStyle = mc.fg; ctx.fillText(tagTxt, mx0 + 5, my0 + 6.2);
        if (isWorking) {
          const pw = Math.max(26, mw), px0 = hx - pw * 0.5, py0 = my0 + 13;
          const prog = 0.25 + 0.70 * (0.5 + 0.5 * Math.sin(t * 3.2));
          roundRectPath(ctx, px0, py0, pw, 3, 1.5);
          ctx.fillStyle = "rgba(90,148,70,0.25)"; ctx.fill();
          roundRectPath(ctx, px0, py0, pw * prog, 3, 1.5);
          ctx.fillStyle = theme.accent; ctx.fill();
        }
      }

      HIT_BOXES.push({ id: staff.id, x: hx - 14 * sc, y: py, w: Math.max(28 * sc, tw), h: 44 * sc });

      if (isWorking || isSelected || isHovered || ROTATING_SPEAKERS.includes(staff.id)) {
        const msg = rt.bubbleText || staff.last_action || ((staff.quips && staff.quips[0]) || staff.duty);
        const shortMsg = msg.length > 44 ? msg.slice(0, 42) + "..." : msg;
        ctx.font = "700 10px ui-sans-serif, system-ui, sans-serif";
        const bw = ctx.measureText(shortMsg).width + 14, bx = hx - bw * 0.5, by = py - 21;
        roundRectPath(ctx, bx, by, bw, 17, 6);
        ctx.fillStyle = isWorking ? "#4A7C3A" : "#3B2818"; ctx.fill();
        ctx.fillStyle = "#FFFDF8"; ctx.fillText(shortMsg, bx + 7, by + 8.8);
      }
      ctx.restore();
    }
  });
}

function drawScene(t) {
  const w = stage.clientWidth || 720, h = stage.clientHeight || 560, theme = THEMES[CURRENT_THEME] || THEMES.day;
  const grad = ctx.createLinearGradient(0, 0, 0, h);
  grad.addColorStop(0, theme.sky[0]); grad.addColorStop(1, theme.sky[1]);
  ctx.fillStyle = grad; ctx.fillRect(0, 0, w, h);
  HIT_BOXES.length = 0;

  const drawList = [];
  buildWorldDrawList(drawList, t, theme);
  STATE.staff.forEach(s => { const rt = AGENTS_RUNTIME[s.id]; if (rt) pushPerson(drawList, s, rt, t, theme); });
  drawList.sort((a, b) => a.depth - b.depth);
  drawList.forEach(item => item.draw());
  drawHandoffBeams(t, theme);

  drawRoomBanner(15.0, 0.6, "Suites Direccion (Alto / Muy Alto)", theme);
  drawRoomBanner(4.4, 0.6, "Estudio · Producto, UX y Movil", theme);
  drawRoomBanner(4.2, 9.8, "Hub AI, Automatizacion y FinOps", theme);
  drawRoomBanner(4.4, 12.75, "Growth, Marketing y Negocio", theme);
  drawRoomBanner(14.5, 9.8, "Ingenieria, QA, Sec y SRE", theme);
  if (typeof drawMiniMap === "function") drawMiniMap(w, h, theme);
}
