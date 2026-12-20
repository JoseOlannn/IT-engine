const DEFAULT_PHASES = [
  {num: 1, name: "Framing", gate: "G1", artifact: "spec.md"},
  {num: 2, name: "Validation", gate: "G2", artifact: "spec.md (critic)"},
  {num: 3, name: "Structuring", gate: "G3", artifact: "plan.md + tasks.md"},
  {num: 4, name: "Credentials", gate: "G4", artifact: "credentials.md"},
  {num: 5, name: "Development", gate: "G5", artifact: "code + PROGRESS.md"},
  {num: 6, name: "Test & Eval", gate: "G6", artifact: "test-plan.md + rubric"},
  {num: 7, name: "Finalization", gate: "G7", artifact: "runbook + retro"}
];

const THEMES = {
  day: { sky:["#F6F4EE","#EFE9DC"], slab:"#E8DFC9", slabSide:"#C7B79A", woodFloor:"#EAD8B9", aiFloor:"#DCEBF9", bizFloor:"#FAE8BE", labFloor:"#E8E2D4", tileFloor:"#F5EFE2", suiteFloor:"#EFE9DE", grass:"#78AB5A", grassEdge:"#4A7C3A", wallTop:"#FFFDF8", wallLeft:"#E5DBC8", wallRight:"#C7B89E", glass:"rgba(91,156,230,0.22)", accent:"#4A7C3A", lampGlow:0.0, screenGlow:0.2, labelBg:"#FFFDF8", labelFg:"#3B2818" },
  sunset: { sky:["#F5E7CE","#FBEEDB"], slab:"#DFC9A6", slabSide:"#BA9B6E", woodFloor:"#DFC092", aiFloor:"#D9E3ED", bizFloor:"#F7DFA0", labFloor:"#DECBB0", tileFloor:"#F3E4CB", suiteFloor:"#EADBC0", grass:"#82AB53", grassEdge:"#507834", wallTop:"#FFF7E8", wallLeft:"#DFC9A6", wallRight:"#BA9B6E", glass:"rgba(238,146,29,0.20)", accent:"#EE921D", lampGlow:0.55, screenGlow:0.45, labelBg:"#FFF8EB", labelFg:"#3B2818" },
  night: { sky:["#1C1510","#241B14"], slab:"#2E2219", slabSide:"#1A120C", woodFloor:"#4A3727", aiFloor:"#1E3145", bizFloor:"#46351A", labFloor:"#261C15", tileFloor:"#32251B", suiteFloor:"#2B2017", grass:"#345229", grassEdge:"#5A9446", wallTop:"#403024", wallLeft:"#2E2219", wallRight:"#1F1610", glass:"rgba(107,169,232,0.18)", accent:"#7EC068", lampGlow:0.9, screenGlow:0.75, labelBg:"#281E17", labelFg:"#FFFDF8" }
};

const MODEL_COLORS = {
  "Gemini 4 Carbon": { bg: "#3B2818", fg: "#FFFDF8", short: "Carbon" },
  "Gemini 4 Carbon (+ /boost)": { bg: "#9F2B1C", fg: "#FFFDF8", short: "Carbon+" },
  "Gemini 4 Neon": { bg: "#4A7C3A", fg: "#FFFDF8", short: "Neon" },
  "Gemini Helium": { bg: "#3B76BA", fg: "#FFFDF8", short: "Helium" },
  "Gemini 4 Argon": { bg: "#3B76BA", fg: "#FFFDF8", short: "Helium" },
  "Gemini 4 Hydrogen": { bg: "#B4690E", fg: "#FFFDF8", short: "Hydrogen" },
  "Orquestador (Sesión)": { bg: "#5C432C", fg: "#FFFDF8", short: "Sesión" }
};

const EFFORT_MATRIX = [
  { level: "Bajo", key: "low", tier: "T0", model: "Gemini 4 Hydrogen", slot: "flash_lite", desc: "Docs desde evidencia, releases, /retro" },
  { level: "Bajo-Medio", key: "low_medium", tier: "T1_fast", model: "Gemini Helium", slot: "flash", desc: "Lectura rápida, FinOps, credenciales, SQL S" },
  { level: "Medio", key: "medium", tier: "T1", model: "Gemini 4 Neon", slot: "flash", desc: "Código S/M, refactorer, tests, mobile, UX, a11y" },
  { level: "Alto", key: "high", tier: "T2", model: "Gemini 4 Carbon", slot: "pro", desc: "Orquestador, architect, critic, debugger, seguridad" },
  { level: "Muy Alto", key: "very_high", tier: "T3", model: "Gemini 4 Carbon (+ /boost)", slot: "pro", desc: "Críticos prod/IAM, incidentes SEV1 o escalado T3" }
];

function deskSlotX(x, w, n, i) {
  if (n <= 1) return +(x + w * 0.5).toFixed(2);
  const pad = n === 2 ? Math.min(0.65, w * 0.23) : 0.55;
  return +(x + pad + (i * (w - pad * 2)) / (n - 1)).toFixed(2);
}

const SEAT_SPOTS = {
  "orquestador":{x:9.83,z:2.61}, "role-cto-advisor":{x:11.07,z:2.61}, "planner":{x:12.93,z:2.61}, "architect":{x:14.17,z:2.61}, "critic":{x:16.65,z:2.61}, "security-reviewer":{x:19.13,z:2.61}, "role-pentester-redteam":{x:20.37,z:2.61},
  "doc-writer":{x:13.75,z:8.21}, "release-manager":{x:15.15,z:8.21}, "retro":{x:16.55,z:8.21}, "credential-checker":{x:19.80,z:12.75},
  "researcher":{x:1.74,z:2.61}, "role-solutions-architect":{x:3.26,z:2.61}, "role-product-owner":{x:5.34,z:2.61}, "role-data-engineer":{x:6.86,z:2.61},
  "role-project-manager":{x:1.74,z:5.01}, "role-ux-ui":{x:3.26,z:5.01}, "role-frontend":{x:5.34,z:5.01}, "role-accessibility":{x:6.86,z:5.01},
  "role-mobile":{x:3.85,z:7.51}, "role-data-analyst":{x:5.05,z:7.51}, "role-data-scientist":{x:6.25,z:7.51}, "role-scrum-delivery":{x:7.45,z:7.51},
  "role-ai-engineer":{x:1.35,z:11.06}, "role-automation":{x:2.55,z:11.06}, "role-mlops-platform":{x:3.75,z:11.06}, "role-dba":{x:5.35,z:11.06}, "role-cloud-finops":{x:7.05,z:11.06},
  "implementer":{x:9.88,z:10.75}, "refactorer":{x:11.23,z:10.75}, "tester":{x:12.98,z:10.75}, "evaluator":{x:14.33,z:10.75}, "role-qa-automation":{x:16.08,z:10.75}, "role-devsecops":{x:17.43,z:10.75},
  "role-software-engineer":{x:9.88,z:12.75}, "role-developer":{x:11.23,z:12.75}, "role-backend-api":{x:12.98,z:12.75}, "role-api-security":{x:14.33,z:12.75}, "role-devops":{x:16.08,z:12.75}, "role-sre":{x:17.43,z:12.75},
  "debugger":{x:9.94,z:14.75}, "performance-profiler":{x:11.46,z:14.75}, "role-observability":{x:13.54,z:14.75}, "role-incident-commander":{x:15.06,z:14.75},
  "role-sysops":{x:19.23,z:14.75}, "role-sysadmin":{x:20.58,z:14.75},
  "role-marketing-pm":{x:1.35,z:13.43}, "role-growth-seo":{x:2.65,z:13.43}, "role-copywriter-brand":{x:3.95,z:13.43}, "role-sales-revops":{x:5.65,z:13.43}, "role-customer-success":{x:7.05,z:13.43},
  "gtm-strategist":{x:1.35,z:15.03}, "business-analyst":{x:2.55,z:15.03}, "role-presales-solutions":{x:3.75,z:15.03}, "role-legal-compliance":{x:5.35,z:15.03}, "role-finance-bizops":{x:7.05,z:15.03}
};

const ROOM_VIEWS = {
  "all":        {x:11.0, z:7.9, zoom:24}, "suites": {x:12.8, z:5.5, zoom:26}, "cowork": {x:4.4, z:4.4, zoom:32},
  "ai-hub":     {x:4.5,  z:11.0, zoom:34}, "business": {x:4.4, z:14.0, zoom:34}, "purple-lab": {x:14.5, z:12.2, zoom:29}, "garden": {x:11.2, z:7.0, zoom:34}
};

const ACTIVITY_SPOTS = {
  coffee: [{x:18.3,z:6.95},{x:19.5,z:6.95},{x:20.6,z:6.95}],
  meeting: [{x:13.9,z:6.35},{x:14.9,z:6.35},{x:15.9,z:6.35}],
  lounge: [{x:1.85,z:7.35},{x:1.85,z:8.15}],
  whiteboard: [{x:2.3,z:1.15},{x:3.4,z:1.15},{x:4.5,z:1.15}],
  racks: [{x:18.35,z:10.35},{x:18.35,z:10.95}],
  chat: [{x:13.4,z:8.95,partnerX:14.4,partnerZ:8.95},{x:7.8,z:8.35,partnerX:8.65,partnerZ:8.35}],
  garden: [{x:9.45,z:8.25},{x:11.85,z:8.25},{x:11.9,z:5.6}]
};
