function drawRug(x1, z1, x2, z2, fill, border) {
  pushFloorPoly(x1, z1, x2, z2, 0.008, fill, border || "rgba(59,40,24,0.22)");
  pushFloorPoly(x1 + 0.14, z1 + 0.14, x2 - 0.14, z2 - 0.14, 0.01, "rgba(255,253,248,0.12)", null);
}

function drawWindowAndLight(drawList, x, z, w, theme) {
  drawList.push({
    depth: isoProject(x + w * 0.5, 0.5, z).depth - 0.1,
    draw: () => {
      const vz = Math.cos(CAM.angle) - Math.sin(CAM.angle);
      if (vz < -0.15) return;
      const colPane = CURRENT_THEME === "night" ? "rgba(56,189,248,0.16)" : (CURRENT_THEME === "sunset" ? "rgba(251,191,36,0.28)" : "rgba(224,242,254,0.45)");
      const colBeam = CURRENT_THEME === "night" ? "rgba(56,189,248,0.05)" : (CURRENT_THEME === "sunset" ? "rgba(245,158,11,0.10)" : "rgba(255,255,255,0.22)");
      const f1 = isoProject(x + 0.1, 0.01, z + 0.18), f2 = isoProject(x + w - 0.1, 0.01, z + 0.18);
      const f3 = isoProject(x + w + 0.65, 0.01, z + 2.35), f4 = isoProject(x + 0.65, 0.01, z + 2.35);
      ctx.save();
      ctx.fillStyle = colBeam;
      ctx.beginPath(); ctx.moveTo(f1.sx, f1.sy); ctx.lineTo(f2.sx, f2.sy); ctx.lineTo(f3.sx, f3.sy); ctx.lineTo(f4.sx, f4.sy); ctx.closePath(); ctx.fill();
      const w1 = isoProject(x, 1.18, z), w2 = isoProject(x + w, 1.18, z), w3 = isoProject(x + w, 0.42, z), w4 = isoProject(x, 0.42, z);
      ctx.fillStyle = colPane; ctx.strokeStyle = "rgba(59,40,24,0.42)"; ctx.lineWidth = 1.2;
      ctx.beginPath(); ctx.moveTo(w1.sx, w1.sy); ctx.lineTo(w2.sx, w2.sy); ctx.lineTo(w3.sx, w3.sy); ctx.lineTo(w4.sx, w4.sy); ctx.closePath(); ctx.fill(); ctx.stroke();
      const midTop = isoProject(x + w * 0.5, 1.18, z), midBot = isoProject(x + w * 0.5, 0.42, z);
      ctx.beginPath(); ctx.moveTo(midTop.sx, midTop.sy); ctx.lineTo(midBot.sx, midBot.sy); ctx.stroke();
      ctx.restore();
    }
  });
}

function drawChairSimple(drawList, cx, cz) {
  const ink = "rgba(59,40,24,0.45)";
  pushPrism(drawList, cx - 0.21, 0.16, cz - 0.18, 0.42, 0.07, 0.36, "#5C432C", "#3B2818", "#2B1D12", ink);
  pushPrism(drawList, cx - 0.18, 0.23, cz + 0.12, 0.36, 0.30, 0.07, "#6F5A45", "#4D3723", "#3B2818", ink);
}

function drawDeskStation(drawList, x, z, w, d, topCol, sideCol, screens, t, theme, hasLamp) {
  const depthMid = isoProject(x + w * 0.5, 0, z + d * 0.5).depth;
  drawList.push({
    depth: depthMid - 0.08,
    draw: () => {
      pushFloorPoly(x + 0.06, z + 0.06, x + w + 0.08, z + d + 0.08, 0.005, "rgba(59,40,24,0.12)", null);
      ctx.save();
      ctx.strokeStyle = "#5C432C"; ctx.lineWidth = Math.max(1.5, CAM.zoom * 0.075);
      [[x + 0.09, z + 0.09], [x + w - 0.09, z + 0.09], [x + 0.09, z + d - 0.09], [x + w - 0.09, z + d - 0.09]].forEach(pt => {
        const b = isoProject(pt[0], 0, pt[1]), tp = isoProject(pt[0], 0.41, pt[1]);
        ctx.beginPath(); ctx.moveTo(b.sx, b.sy); ctx.lineTo(tp.sx, tp.sy); ctx.stroke();
      });
      ctx.restore();
    }
  });
  const ink = "rgba(59,40,24,0.45)";
  pushPrism(drawList, x, 0.39, z, w, 0.06, d, topCol, sideCol, hexShade(sideCol, -18), ink);
  const list = Array.isArray(screens) && screens.length ? screens : ["code"];
  const n = list.length;
  for (let i = 0; i < n; i++) {
    const mx = deskSlotX(x, w, n, i), chZ = z + d + 0.06;
    pushPrism(drawList, mx - 0.21, 0.16, chZ, 0.42, 0.07, 0.36, "#5C432C", "#3B2818", "#2B1D12", ink);
    pushPrism(drawList, mx - 0.18, 0.23, chZ + 0.30, 0.36, 0.30, 0.07, "#6F5A45", "#4D3723", "#3B2818", ink);
    pushPrism(drawList, mx - 0.16, 0.452, z + d - 0.18, 0.32, 0.015, 0.11, "#5C432C", "#3B2818", "#2B1D12");
    pushMonitor(drawList, mx, 0, z + d * 0.38, list[i] || "code", t, theme);
  }

  if (hasLamp) {
    drawList.push({
      depth: depthMid + 0.10,
      draw: () => {
        const lp = isoProject(x + w - 0.2, 0.62, z + 0.22);
        const r = Math.max(8, CAM.zoom * 0.52);
        if (theme.lampGlow > 0.05) {
          const g = ctx.createRadialGradient(lp.sx, lp.sy, 1, lp.sx, lp.sy, r * 2.2);
          g.addColorStop(0, "rgba(251,191,36," + (0.38 * theme.lampGlow) + ")");
          g.addColorStop(1, "rgba(251,191,36,0)");
          ctx.fillStyle = g; ctx.beginPath(); ctx.arc(lp.sx, lp.sy, r * 2.2, 0, Math.PI * 2); ctx.fill();
        }
        ctx.fillStyle = "#5C432C"; ctx.fillRect(lp.sx - 1.5, lp.sy, 3, 6);
        ctx.fillStyle = "#EE921D"; ctx.beginPath(); ctx.arc(lp.sx, lp.sy, 4.4, Math.PI, 0); ctx.fill();
        ctx.strokeStyle = "#3B2818"; ctx.lineWidth = 1; ctx.stroke();
      }
    });
  }
}

function drawLayeredPlant(drawList, x, z, t) {
  pushFloorPoly(x + 0.03, z + 0.03, x + 0.36, z + 0.36, 0.006, "rgba(59,40,24,0.14)", null);
  pushPrism(drawList, x, 0, z, 0.34, 0.26, 0.34, "#FFFDF8", "#DFC9A6", "#B89B70", "rgba(59,40,24,0.45)");
  drawList.push({
    depth: isoProject(x + 0.17, 0.48, z + 0.17).depth + 0.05,
    draw: () => {
      const p = isoProject(x + 0.17, 0.44, z + 0.17), sw = Math.sin(t * 1.3 + x) * 1.1, r = Math.max(4.5, CAM.zoom * 0.24);
      ctx.fillStyle = "#4A7C3A"; ctx.beginPath(); ctx.arc(p.sx + sw * 0.6, p.sy + 1, r * 1.05, 0, Math.PI * 2); ctx.fill();
      ctx.strokeStyle = "#3B2818"; ctx.lineWidth = 1; ctx.stroke();
      ctx.fillStyle = "#6BA353"; ctx.beginPath(); ctx.arc(p.sx + sw, p.sy - 1.5, r * 0.85, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = "#95C97B"; ctx.beginPath(); ctx.arc(p.sx - r * 0.28 + sw, p.sy - r * 0.28, r * 0.5, 0, Math.PI * 2); ctx.fill();
    }
  });
}

function drawBarStool(drawList, x, z) {
  pushFloorPoly(x - 0.14, z - 0.14, x + 0.14, z + 0.14, 0.006, "rgba(59,40,24,0.13)", null);
  drawList.push({
    depth: isoProject(x, 0, z).depth + 0.04,
    draw: () => {
      const b = isoProject(x, 0, z), top = isoProject(x, 0.34, z), rad = Math.max(4, CAM.zoom * 0.17);
      ctx.strokeStyle = "#4D3723"; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(b.sx, b.sy); ctx.lineTo(top.sx, top.sy); ctx.stroke();
      ctx.fillStyle = "#9a6b3f"; ctx.beginPath(); ctx.ellipse(top.sx, top.sy, rad, rad * 0.58, 0, 0, Math.PI * 2); ctx.fill();
      ctx.strokeStyle = "#5c3c20"; ctx.lineWidth = 1; ctx.stroke();
    }
  });
}
