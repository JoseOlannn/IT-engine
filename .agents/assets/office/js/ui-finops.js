function renderFinopsTab(fin, health) {
  const realRuns = fin.real_model_runs || {}, totalReal = Object.values(realRuns).reduce((a, b) => a + b, 0);
  const totalRoster = Object.values(fin.roster_mix || {}).reduce((a, b) => a + b, 0) || 51;
  const routes = Array.isArray(health && health.recent_routes) ? health.recent_routes : [];
  const routesHtml = routes.length
    ? routes.slice(0, 5).map(r => `<div class="route-row"><span class="chip chip-model">${escHtml(r.tier || "T2")} · ${escHtml(r.effort || "Alto")}</span><span style="min-width:0;flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${escHtml(r.summary || "")}</span></div>`).join("")
    : '<div style="font-size:10px;color:#6F5A45;">Aun no hay cambios de esfuerzo registrados en esta sesion.</div>';

  return `<div class="card"><div class="card-title">Uso Real en Antigravity (${totalReal} eventos)</div>` +
    ["Gemini 4 Carbon [pro]", "Gemini 4 Neon [flash]", "Gemini 4 Argon [flash]", "Gemini 4 Hydrogen [flash_lite]", "Orquestador [inherit]"].map(k => {
      const cnt = realRuns[k] || 0, pct = totalReal > 0 ? Math.round((cnt / totalReal) * 100) : 0;
      return `<div style="margin-bottom:6px;"><div style="display:flex;justify-content:space-between;font-size:11px;margin-bottom:2px;"><b>${escHtml(k)}</b><span>${cnt} (${pct}%)</span></div><div class="bar-track"><div class="bar-fill" style="width:${pct}%;background:#5A9446;"></div></div></div>`;
    }).join("") + `</div><div class="card card-live"><div class="card-title" style="color:#4A7C3A;">Cambios Recientes de Esfuerzo (Bajo -> Muy Alto)</div>${routesHtml}</div><div class="card"><div class="card-title">Escala de Esfuerzo (${totalRoster} roles)</div>` +
    (EFFORT_MATRIX || []).map(e => `<div style="font-size:11px;padding:4px 0;border-top:1px solid #EFE9DC;"><div style="display:flex;justify-content:space-between;"><b>${escHtml(e.level)} (${escHtml(e.tier)})</b><span>${escHtml(e.model)}</span></div><div style="font-size:10px;color:#6F5A45;">${escHtml(e.desc)}</div></div>`).join("") +
    `<div style="font-size:11px;margin-top:6px;padding-top:6px;border-top:1px solid #D6CCB8;">Log tests: <b>${fmtBytes(fin.test_log_bytes || 0)}</b> · Ahorro: <b>${fmtBytes(fin.saved_test_bytes || 0)}</b> (~<b>${fin.est_saved_tokens || 0} tokens</b>)</div></div>`;
}
