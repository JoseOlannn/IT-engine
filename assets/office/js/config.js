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
  day: { sky:["#e7e5e0","#efede8"], slab:"#dcd9d0", slabSide:"#c4c0b5", woodFloor:"#dfd1be", aiFloor:"#dde4e2", bizFloor:"#ece7dc", labFloor:"#3f444d", tileFloor:"#eae7e0", suiteFloor:"#e2e5ea", grass:"#c5d1bc", grassEdge:"#9eb092", wallTop:"#f5f4f0", wallLeft:"#d4d1c8", wallRight:"#b6b2a7", glass:"rgba(15,118,110,0.16)", accent:"#0f766e", lampGlow:0.0, screenGlow:0.2, labelBg:"rgba(250,250,249,0.94)", labelFg:"#18181b" },
  sunset: { sky:["#e9dfd1","#f4ece0"], slab:"#d6cab9", slabSide:"#bba992", woodFloor:"#d8c0a2", aiFloor:"#e2dad0", bizFloor:"#ece2d4", labFloor:"#433e3c", tileFloor:"#efe8dc", suiteFloor:"#e5ddd1", grass:"#bcc9ad", grassEdge:"#95a685", wallTop:"#f7f2e9", wallLeft:"#d6cab9", wallRight:"#b5a590", glass:"rgba(180,83,9,0.16)", accent:"#0f766e", lampGlow:0.55, screenGlow:0.45, labelBg:"rgba(250,246,240,0.95)", labelFg:"#292524" },
  night: { sky:["#111214","#18191c"], slab:"#202226", slabSide:"#141518", woodFloor:"#463a2e", aiFloor:"#1d2829", bizFloor:"#272421", labFloor:"#23262c", tileFloor:"#25272d", suiteFloor:"#1f2228", grass:"#28362c", grassEdge:"#344739", wallTop:"#32353d", wallLeft:"#23252b", wallRight:"#17181c", glass:"rgba(45,212,191,0.14)", accent:"#2dd4bf", lampGlow:0.9, screenGlow:0.75, labelBg:"rgba(24,25,28,0.94)", labelFg:"#f4f4f5" }
};

const MODEL_COLORS = {
  "Gemini 4 Carbon": { bg: "#18181b", fg: "#fafaf9", short: "Carbon" },
  "Gemini 4 Carbon (+ /boost)": { bg: "#7f1d1d", fg: "#fef2f2", short: "Carbon+" },
  "Gemini 4 Neon": { bg: "#0f766e", fg: "#f0fdfa", short: "Neon" },
  "Gemini 4 Argon": { bg: "#334155", fg: "#f8fafc", short: "Argon" },
  "Gemini 4 Hydrogen": { bg: "#52525b", fg: "#f4f4f5", short: "Hydrogen" },
  "Orquestador (Sesión)": { bg: "#27272a", fg: "#f4f4f5", short: "Sesión" }
};

const EFFORT_MATRIX = [
  { level: "Bajo", key: "low", tier: "T0", model: "Gemini 4 Hydrogen", slot: "flash_lite", desc: "Docs desde evidencia, releases, /retro" },
  { level: "Bajo-Medio", key: "low_medium", tier: "T1_fast", model: "Gemini 4 Argon", slot: "flash", desc: "Lectura rápida, FinOps, credenciales, SQL S" },
  { level: "Medio", key: "medium", tier: "T1", model: "Gemini 4 Neon", slot: "flash", desc: "Código S/M, refactorer, tests, mobile, UX, a11y" },
  { level: "Alto", key: "high", tier: "T2", model: "Gemini 4 Carbon", slot: "pro", desc: "Orquestador, architect, critic, debugger, seguridad" },
  { level: "Muy Alto", key: "very_high", tier: "T3", model: "Gemini 4 Carbon (+ /boost)", slot: "pro", desc: "Críticos prod/IAM, incidentes SEV1 o escalado T3" }
];

const SEAT_SPOTS = {
  "orquestador":{x:9.8,z:2.1}, "planner":{x:12.8,z:2.1}, "architect":{x:14.2,z:2.1}, "critic":{x:16.8,z:2.1}, "security-reviewer":{x:19.8,z:2.1},
  "doc-writer":{x:13.3,z:7.6}, "release-manager":{x:14.5,z:7.6}, "retro":{x:15.7,z:7.6}, "credential-checker":{x:19.8,z:12.8},
  "researcher":{x:1.7,z:2.1}, "role-solutions-architect":{x:3.3,z:2.1}, "role-product-owner":{x:4.9,z:2.1}, "role-data-engineer":{x:6.5,z:2.1},
  "role-project-manager":{x:1.7,z:4.4}, "role-ux-ui":{x:3.3,z:4.4}, "role-frontend":{x:4.9,z:4.4}, "role-accessibility":{x:6.5,z:4.4},
  "role-mobile":{x:4.4,z:7.0}, "role-data-analyst":{x:5.6,z:7.0}, "role-data-scientist":{x:6.8,z:7.0},
  "role-ai-engineer":{x:1.8,z:11.4}, "role-automation":{x:3.7,z:11.4}, "role-dba":{x:5.6,z:11.4}, "role-cloud-finops":{x:7.4,z:11.4},
  "implementer":{x:9.8,z:10.1}, "refactorer":{x:11.3,z:10.1}, "tester":{x:12.8,z:10.1}, "evaluator":{x:14.3,z:10.1}, "role-qa-automation":{x:15.8,z:10.1}, "role-devsecops":{x:17.3,z:10.1},
  "role-software-engineer":{x:9.8,z:12.1}, "role-developer":{x:11.3,z:12.1}, "role-backend-api":{x:12.8,z:12.1}, "role-api-security":{x:14.3,z:12.1}, "role-devops":{x:15.8,z:12.1}, "role-sre":{x:17.3,z:12.1},
  "debugger":{x:9.8,z:14.1}, "performance-profiler":{x:11.6,z:14.1}, "role-observability":{x:13.4,z:14.1}, "role-incident-commander":{x:15.2,z:14.1},
  "role-sysops":{x:18.8,z:14.2}, "role-sysadmin":{x:20.2,z:14.2},
  "role-marketing-pm":{x:1.4,z:13.4}, "role-growth-seo":{x:2.85,z:13.4}, "role-copywriter-brand":{x:4.3,z:13.4}, "role-sales-revops":{x:5.75,z:13.4}, "role-customer-success":{x:7.2,z:13.4},
  "gtm-strategist":{x:1.8,z:14.8}, "business-analyst":{x:3.5,z:14.8}, "role-legal-compliance":{x:5.2,z:14.8}, "role-finance-bizops":{x:6.9,z:14.8}
};

const ROOM_VIEWS = {
  "all":        {x:11.0, z:7.9, zoom:25}, "suites": {x:15.0, z:2.6, zoom:33}, "cowork": {x:4.4, z:4.4, zoom:32},
  "ai-hub":     {x:4.5,  z:11.0, zoom:34}, "business": {x:4.4, z:14.0, zoom:34}, "purple-lab": {x:14.5, z:12.2, zoom:29}, "garden": {x:11.2, z:7.0, zoom:34}
};

const ACTIVITY_SPOTS = {
  coffee: [{x:18.0,z:7.1},{x:19.0,z:7.1},{x:19.9,z:7.1}],
  lounge: [{x:1.9,z:7.4},{x:2.3,z:8.1}],
  whiteboard: [{x:2.4,z:1.5},{x:3.4,z:1.5},{x:4.4,z:1.5}],
  racks: [{x:18.3,z:10.6},{x:19.5,z:11.1}],
  chat: [{x:13.6,z:6.5,partnerX:14.6,partnerZ:6.5},{x:7.3,z:7.8,partnerX:8.3,partnerZ:7.8}],
  garden: [{x:9.6,z:8.1},{x:11.6,z:8.1},{x:11.6,z:5.7}]
};
