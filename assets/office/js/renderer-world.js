function isoProject(wx, wy, wz) {
  const cx = wx - CAM.x, cz = wz - CAM.z, cosA = Math.cos(CAM.angle), sinA = Math.sin(CAM.angle);
  const rx = cx * cosA - cz * sinA, rz = cx * sinA + cz * cosA;
  const w = stage.clientWidth || 720, h = stage.clientHeight || 560;
  return { sx: w * 0.5 + (rx - rz) * CAM.zoom, sy: h * 0.52 + (rx + rz) * CAM.zoom * 0.52 - wy * CAM.zoom * 1.05, depth: rx + rz };
}

function roundRectPath(c, x, y, w, h, r) {
  const rr = Math.min(r, w * 0.5, h * 0.5);
  c.beginPath(); c.moveTo(x + rr, y);
  c.arcTo(x + w, y, x + w, y + h, rr); c.arcTo(x + w, y + h, x, y + h, rr);
  c.arcTo(x, y + h, x, y, rr); c.arcTo(x, y, x + w, y, rr); c.closePath();
}

function hexShade(hex, amt) {
  const clean = (hex || "#64748b").replace("#", "");
  const num = parseInt(clean.length === 3 ? clean.split("").map(x => x + x).join("") : clean, 16);
  const clamp = v => Math.max(0, Math.min(255, v));
  return "rgb(" + clamp(((num >> 16) & 255) + amt) + "," + clamp(((num >> 8) & 255) + amt) + "," + clamp((num & 255) + amt) + ")";
}

function pushFloorPoly(x1, z1, x2, z2, y, fill, stroke) {
  const p1 = isoProject(x1, y, z1), p2 = isoProject(x2, y, z1), p3 = isoProject(x2, y, z2), p4 = isoProject(x1, y, z2);
  ctx.beginPath(); ctx.moveTo(p1.sx, p1.sy); ctx.lineTo(p2.sx, p2.sy); ctx.lineTo(p3.sx, p3.sy); ctx.lineTo(p4.sx, p4.sy); ctx.closePath();
  ctx.fillStyle = fill; ctx.fill();
  if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = 1; ctx.stroke(); }
}

function drawFloorGrid(x1, z1, x2, z2, stepX, stepZ, col) {
  ctx.strokeStyle = col; ctx.lineWidth = 0.6;
  for (let x = x1 + stepX; x < x2; x += stepX) {
    const a = isoProject(x, 0, z1), b = isoProject(x, 0, z2);
    ctx.beginPath(); ctx.moveTo(a.sx, a.sy); ctx.lineTo(b.sx, b.sy); ctx.stroke();
  }
  for (let z = z1 + stepZ; z < z2; z += stepZ) {
    const a = isoProject(x1, 0, z), b = isoProject(x2, 0, z);
    ctx.beginPath(); ctx.moveTo(a.sx, a.sy); ctx.lineTo(b.sx, b.sy); ctx.stroke();
  }
}

function pushPrism(drawList, x, y, z, w, h, d, topCol, leftCol, rightCol, border) {
  drawList.push({
    depth: isoProject(x + w * 0.5, y, z + d * 0.5).depth,
    draw: () => {
      const t1 = isoProject(x, y + h, z), t2 = isoProject(x + w, y + h, z), t3 = isoProject(x + w, y + h, z + d), t4 = isoProject(x, y + h, z + d);
      const b1 = isoProject(x, y, z), b2 = isoProject(x + w, y, z), b3 = isoProject(x + w, y, z + d), b4 = isoProject(x, y, z + d);
      const vx = Math.cos(CAM.angle) + Math.sin(CAM.angle), vz = Math.cos(CAM.angle) - Math.sin(CAM.angle);
      const faceX = vx >= 0 ? [t2, t3, b3, b2, rightCol] : [t4, t1, b1, b4, rightCol];
      const faceZ = vz >= 0 ? [t4, t3, b3, b4, leftCol] : [t1, t2, b2, b1, leftCol];
      [faceX, faceZ, [t1, t2, t3, t4, topCol]].forEach(f => {
        ctx.beginPath(); ctx.moveTo(f[0].sx, f[0].sy); ctx.lineTo(f[1].sx, f[1].sy); ctx.lineTo(f[2].sx, f[2].sy); ctx.lineTo(f[3].sx, f[3].sy); ctx.closePath();
        ctx.fillStyle = f[4]; ctx.fill();
        if (border) { ctx.strokeStyle = border; ctx.lineWidth = 0.7; ctx.stroke(); }
      });
    }
  });
}

function drawScreenPixels(px, py, pw, ph, kind, t, theme) {
  ctx.fillStyle = "#2B1D12"; ctx.fillRect(px - pw * 0.5, py - ph, pw, ph);
  const step = Math.floor(t * 2.5) % 4;
  if (kind === "radar" || kind === "sec") {
    ctx.strokeStyle = theme.accent; ctx.lineWidth = 1; ctx.beginPath(); ctx.arc(px, py - ph * 0.5, Math.min(pw, ph) * 0.32, 0, Math.PI * 2); ctx.stroke();
    ctx.fillStyle = "#EE921D"; ctx.fillRect(px + (step - 2), py - ph * 0.6, 2, 2);
  } else if (kind === "kpi" || kind === "finops" || kind === "metrics") {
    [theme.accent, "#F6CE55", "#5B9CE6"].forEach((col, i) => {
      const bh = 2 + ((i + step) % 3) * (ph * 0.22);
      ctx.fillStyle = col; ctx.fillRect(px - pw * 0.32 + i * (pw * 0.22), py - 2 - bh, pw * 0.16, bh);
    });
  } else {
    const colA = (kind === "test" || kind === "server") ? "#7EC068" : "#F6CE55";
    const colB = (kind === "diff" || kind === "vault") ? "#EE921D" : "#5B9CE6";
    for (let l = 0; l < 3; l++) { ctx.fillStyle = l === step % 3 ? colA : colB; ctx.fillRect(px - pw * 0.36, py - ph + 2 + l * 3, pw * (0.45 + ((l + step) % 2) * 0.25), 1.5); }
  }
}

function pushMonitor(drawList, x, y, z, screenKind, t, theme) {
  drawList.push({
    depth: isoProject(x, y, z).depth + 0.08,
    draw: () => {
      const p = isoProject(x, y + 0.52, z), pw = Math.max(10, CAM.zoom * 0.42), ph = Math.max(7, CAM.zoom * 0.28);
      if (theme.screenGlow > 0.15) {
        ctx.fillStyle = "rgba(246,206,85," + (0.12 * theme.screenGlow) + ")";
        ctx.beginPath(); ctx.ellipse(p.sx, p.sy + 4, pw * 0.72, ph * 0.42, 0, 0, Math.PI * 2); ctx.fill();
      }
      ctx.fillStyle = "#5C432C"; ctx.fillRect(p.sx - 1.5, p.sy, 3, 4);
      ctx.fillStyle = "#3B2818"; ctx.fillRect(p.sx - pw * 0.5 - 1, p.sy - ph - 1, pw + 2, ph + 2);
      drawScreenPixels(p.sx, p.sy, pw, ph, screenKind, t, theme);
    }
  });
}

function drawRoomBanner(wx, wz, label, theme) {
  const p = isoProject(wx, 1.55, wz), ink = CURRENT_THEME === "night" ? "#8C7055" : "#3B2818";
  ctx.font = "800 10px ui-sans-serif, system-ui, sans-serif";
  const bw = ctx.measureText(label).width + 16;
  roundRectPath(ctx, p.sx - bw * 0.5, p.sy - 6.5, bw, 17, 7);
  ctx.fillStyle = ink; ctx.fill();
  roundRectPath(ctx, p.sx - bw * 0.5, p.sy - 8.5, bw, 17, 7);
  ctx.fillStyle = theme.labelBg; ctx.fill();
  ctx.strokeStyle = ink; ctx.lineWidth = 1.3; ctx.stroke();
  ctx.fillStyle = theme.labelFg; ctx.textBaseline = "middle"; ctx.fillText(label, p.sx - bw * 0.5 + 8, p.sy);
}

function buildWorldDrawList(drawList, t, theme) {
  const ink = CURRENT_THEME === "night" ? "rgba(140,112,85,0.45)" : "rgba(59,40,24,0.42)";
  pushFloorPoly(-0.35, -0.35, 22.9, 16.5, -0.09, "rgba(59,40,24,0.12)", null);
  pushFloorPoly(-0.6, -0.6, 22.6, 16.2, -0.05, theme.slab, ink);
  pushFloorPoly(0.4, 0.4, 8.8, 9.4, 0, theme.woodFloor, ink);
  drawFloorGrid(0.4, 0.4, 8.8, 9.4, 8.4, 0.9, "rgba(59,40,24,0.10)");
  pushFloorPoly(0.4, 9.5, 8.8, 12.5, 0, theme.aiFloor, ink);
  pushFloorPoly(0.4, 12.55, 8.8, 15.5, 0, theme.bizFloor || theme.tileFloor, ink);
  pushFloorPoly(8.9, 4.2, 21.6, 9.4, 0, theme.tileFloor, ink);
  drawFloorGrid(8.9, 4.2, 21.6, 9.4, 1.6, 1.3, "rgba(59,40,24,0.08)");
  pushFloorPoly(8.9, 0.4, 21.6, 4.2, 0, theme.suiteFloor, ink);
  pushFloorPoly(8.9, 9.5, 21.6, 15.5, 0, theme.labFloor, ink);
  drawFloorGrid(8.9, 9.5, 21.6, 15.5, 2.0, 2.0, CURRENT_THEME === "night" ? "rgba(255,253,248,0.06)" : "rgba(59,40,24,0.08)");
  const hallCol = CURRENT_THEME === "night" ? "#35281E" : "#F2EADF";
  pushFloorPoly(8.45, 0.44, 8.95, 15.45, 0.004, hallCol, ink);
  pushFloorPoly(8.45, 4.22, 21.55, 4.92, 0.004, hallCol, ink);
  pushFloorPoly(0.44, 8.72, 21.55, 9.45, 0.004, hallCol, ink);
  pushFloorPoly(9.0, 5.0, 12.4, 8.6, 0.03, theme.grass, theme.grassEdge);

  drawRug(0.7, 6.8, 2.9, 8.7, "rgba(238,146,29,0.16)", ink);
  pushPrism(drawList, 0.4, 0, 0.3, 8.5, 1.35, 0.14, theme.wallTop, theme.wallLeft, theme.wallRight, ink);
  pushPrism(drawList, 8.9, 0, 0.3, 6.3, 1.35, 0.14, theme.wallTop, theme.wallLeft, theme.wallRight, ink);
  pushPrism(drawList, 15.2, 0, 0.3, 6.4, 1.35, 0.14, theme.wallTop, theme.wallLeft, theme.wallRight, ink);
  pushPrism(drawList, 0.3, 0, 0.3, 0.14, 1.35, 15.2, theme.wallTop, theme.wallLeft, theme.wallRight, ink);
  [2.2, 6.2, 10.2, 14.0, 17.8].forEach(wx => drawWindowAndLight(drawList, wx, 0.44, 2.1, theme));

  for (let i = 0; i < 4; i++) {
    const sx = 9.0 + i * 3.1;
    drawRug(sx + 0.25, 1.1, sx + 2.85, 3.7, "rgba(90,148,70,0.09)", "rgba(59,40,24,0.22)");
    pushPrism(drawList, sx, 0, 4.12, 2.32, 1.0, 0.08, theme.glass, theme.glass, theme.glass, "rgba(59,40,24,0.34)");
    pushFloorPoly(sx + 2.35, 4.08, sx + 3.05, 4.24, 0.006, "rgba(90,148,70,0.16)", null);
    if (i > 0) pushPrism(drawList, sx, 0, 0.44, 0.12, 1.25, 3.7, theme.wallTop, theme.wallLeft, theme.wallRight);
    const suiteStaff = STATE.staff.filter(st => st.room === ("suite-" + (i + 1)));
    const screens = suiteStaff.length ? suiteStaff.map(st => st.screen || "arch") : ["arch"];
    drawDeskStation(drawList, sx + 0.30, 1.65, 2.30, 0.72, "#FFFDF8", "#C7B89E", screens, t, theme, true);
  }

  pushPrism(drawList, 0.85, 0, 7.05, 0.72, 0.42, 1.45, "#6F5A45", "#5C432C", "#3B2818");
  pushPrism(drawList, 0.85, 0.42, 7.05, 0.22, 0.36, 1.45, "#8C7055", "#6F5A45", "#4D3723");
  pushPrism(drawList, 6.2, 0, 0.52, 1.8, 1.2, 0.35, "#78350f", "#5c2b0e", "#451a03");
  [0.7, 8.3, 20.9].forEach(px => drawLayeredPlant(drawList, px, 0.6, t));
  drawLayeredPlant(drawList, 0.7, 14.8, t);
  pushPrism(drawList, 1.8, 0.25, 0.48, 3.4, 1.1, 0.1, "#FFFDF8", "#EFE9DC", "#D6CCB8", "#3B2818");

  [[1.1,1.65],[4.7,1.65],[1.1,4.05],[4.7,4.05]].forEach((pos, idx) => {
    drawDeskStation(drawList, pos[0], pos[1], 2.8, 0.72, "#FFFDF8", "#D6CCB8", [idx % 2 === 0 ? "arch" : "etl", idx % 2 === 0 ? "ui" : "kpi"], t, theme, idx === 2);
  });
  drawDeskStation(drawList, 3.8, 6.55, 3.9, 0.72, "#FFFDF8", "#D6CCB8", ["ui", "kpi", "ml"], t, theme, false);
  [[1.0,10.1],[4.7,10.1]].forEach((pos, idx) => {
    drawDeskStation(drawList, pos[0], pos[1], 3.0, 0.72, "#FFFDF8", "#C7B89E", [idx === 0 ? "ml" : "db", idx === 0 ? "cicd" : "finops"], t, theme, idx === 0);
  });
  drawDeskStation(drawList, 0.8, 12.55, 3.7, 0.64, "#FFFDF8", "#DFC9A6", ["kpi", "web", "docs"], t, theme, true);
  drawDeskStation(drawList, 5.05, 12.55, 2.6, 0.64, "#FFFDF8", "#DFC9A6", ["kpi", "finops"], t, theme, false);
  [[1.0,14.15],[4.7,14.15]].forEach((pos, idx) => {
    drawDeskStation(drawList, pos[0], pos[1], 3.0, 0.64, "#FFFDF8", "#DFC9A6", [idx === 0 ? "web" : "docs", idx === 0 ? "kpi" : "finops"], t, theme, idx === 0);
  });

  pushFloorPoly(13.2, 5.05, 16.4, 6.25, 0.005, "rgba(59,40,24,0.12)", null);
  pushPrism(drawList, 13.4, 0, 5.15, 2.8, 0.45, 1.0, "#9a6b3f", "#78512d", "#5c3c20", "rgba(59,40,24,0.22)");
  pushPrism(drawList, 13.3, 0.45, 4.55, 2.8, 1.0, 0.1, "#3B2818", "#4D3723", "#2B1D12");
  drawList.push({ depth: isoProject(14.7, 0.9, 4.62).depth + 0.05, draw: () => { const p = isoProject(14.7, 0.95, 4.66); drawScreenPixels(p.sx, p.sy, Math.max(20, CAM.zoom * 1.1), Math.max(11, CAM.zoom * 0.5), "finops", t, theme); } });
  [13.9, 14.9, 15.9].forEach(mx => drawChairSimple(drawList, mx, 6.35));

  pushPrism(drawList, 17.8, 0, 5.15, 2.6, 0.52, 0.78, "#FFFDF8", "#E5DBC8", "#C7B89E");
  pushPrism(drawList, 18.4, 0.52, 5.27, 0.6, 0.5, 0.45, "#4D3723", "#3B2818", "#2B1D12");
  [18.3, 19.6].forEach(bx => drawBarStool(drawList, bx, 6.45));
  drawList.push({ depth: isoProject(18.7, 1.1, 5.5).depth + 0.05, draw: () => {
    for (let s = 0; s < 2; s++) {
      const rise = (t * 0.65 + s * 0.5) % 1, sp = isoProject(18.7 + Math.sin(t * 1.8 + s) * 0.05, 1.05 + rise * 0.55, 5.5);
      ctx.fillStyle = "rgba(255,253,248," + (0.55 * (1 - rise)) + ")"; ctx.beginPath(); ctx.arc(sp.sx, sp.sy, 2 + rise * 2.5, 0, Math.PI * 2); ctx.fill();
    }
  } });

  drawDeskStation(drawList, 13.2, 7.25, 3.9, 0.72, "#FAF6EE", "#D6CCB8", ["docs", "cicd", "retro"], t, theme, false);
  drawDeskStation(drawList, 18.85, 11.85, 1.9, 0.66, "#FAF6EE", "#C4B199", ["vault"], t, theme, true);
  drawDeskStation(drawList, 18.65, 13.85, 2.5, 0.66, "#FAF6EE", "#C4B199", ["server", "cicd"], t, theme, false);

  [[9.3,9.85],[12.4,9.85],[15.5,9.85],[9.3,11.85],[12.4,11.85],[15.5,11.85]].forEach((pos, idx) => {
    drawDeskStation(drawList, pos[0], pos[1], 2.5, 0.66, "#FFFDF8", "#C7B89E", [idx % 2 === 0 ? "code" : "diff", idx % 2 === 0 ? "test" : "metrics"], t, theme, idx % 3 === 0);
  });
  [[9.3,13.85],[12.9,13.85]].forEach((pos, idx) => {
    drawDeskStation(drawList, pos[0], pos[1], 2.8, 0.66, "#FFFDF8", "#C7B89E", [idx === 0 ? "diff" : "metrics", idx === 0 ? "metrics" : "radar"], t, theme, idx === 0);
  });
  [18.8, 20.1].forEach((rx, rIdx) => {
    pushPrism(drawList, rx, 0, 9.85, 0.85, 1.45, 0.75, "#5C432C", "#3B2818", "#2B1D12", "#6F5A45");
    drawList.push({ depth: isoProject(rx + 0.4, 0.7, 10.63).depth + 0.04, draw: () => {
      for (let row = 0; row < 5; row++) {
        const lp = isoProject(rx + 0.2 + (row % 2) * 0.25, 0.25 + row * 0.22, 10.63), on = Math.sin(t * 4 + row * 1.9 + rIdx * 2.5) > -0.2;
        ctx.fillStyle = on ? (row === 0 ? "#F6CE55" : theme.accent) : "#2B1D12"; ctx.fillRect(lp.sx, lp.sy, 3, 2);
      }
    } });
  });

  drawList.push({ depth: isoProject(10.7, 0.05, 7.2).depth, draw: () => {
    const p = isoProject(10.7, 0.05, 7.2), rx = CAM.zoom * 0.85, ry = CAM.zoom * 0.42;
    ctx.fillStyle = CURRENT_THEME === "night" ? "#26486B" : "#5B9CE6"; ctx.beginPath(); ctx.ellipse(p.sx, p.sy, rx, ry, 0, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = "#3B2818"; ctx.lineWidth = 1.6; ctx.stroke();
    for (let k = 0; k < 2; k++) {
      const ang = t * (0.7 + k * 0.35) + k * Math.PI;
      ctx.fillStyle = k === 0 ? "#EE921D" : "#FFFDF8"; ctx.beginPath(); ctx.ellipse(p.sx + Math.cos(ang) * rx * 0.5, p.sy + Math.sin(ang) * ry * 0.5, 3.6, 1.8, ang + 1.2, 0, Math.PI * 2); ctx.fill();
    }
  } });
  pushPrism(drawList, 9.7, 0.03, 6.1, 0.32, 0.9, 0.32, "#78350F", "#5C3C20", "#3B2818", "#3B2818");
  drawList.push({ depth: isoProject(9.86, 1.3, 6.26).depth + 0.1, draw: () => {
    const sway = Math.sin(t * 1.2) * 1.6, c = isoProject(9.86, 1.25, 6.26), r = CAM.zoom * 0.78;
    ctx.fillStyle = "#4A7C3A"; ctx.beginPath(); ctx.arc(c.sx + sway, c.sy, r, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = "#3B2818"; ctx.lineWidth = 1.2; ctx.stroke();
    ctx.fillStyle = "#6BA353"; ctx.beginPath(); ctx.arc(c.sx - r * 0.3 + sway, c.sy - r * 0.22, r * 0.6, 0, Math.PI * 2); ctx.fill();
  } });
}
