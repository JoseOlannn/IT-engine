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
  day: { sky:["#F6F4EE","#EFE9DC"], slab:"#E8DFC9", slabSide:"#C7B79A", woodFloor:"#EAD8B9", aiFloor:"#DCEBF9", bizFloor:"#FAE8BE", labFloor:"#3B2D22", tileFloor:"#F5EFE2", suiteFloor:"#EFE9DE", grass:"#78AB5A", grassEdge:"#4A7C3A", wallTop:"#FFFDF8", wallLeft:"#E5DBC8", wallRight:"#C7B89E", glass:"rgba(91,156,230,0.22)", accent:"#4A7C3A", lampGlow:0.0, screenGlow:0.2, labelBg:"#FFFDF8", labelFg:"#3B2818" },
  sunset: { sky:["#F5E7CE","#FBEEDB"], slab:"#DFC9A6", slabSide:"#BA9B6E", woodFloor:"#DFC092", aiFloor:"#D9E3ED", bizFloor:"#F7DFA0", labFloor:"#433124", tileFloor:"#F3E4CB", suiteFloor:"#EADBC0", grass:"#82AB53", grassEdge:"#507834", wallTop:"#FFF7E8", wallLeft:"#DFC9A6", wallRight:"#BA9B6E", glass:"rgba(238,146,29,0.20)", accent:"#EE921D", lampGlow:0.55, screenGlow:0.45, labelBg:"#FFF8EB", labelFg:"#3B2818" },
  night: { sky:["#1C1510","#241B14"], slab:"#2E2219", slabSide:"#1A120C", woodFloor:"#4A3727", aiFloor:"#1E3145", bizFloor:"#46351A", labFloor:"#261C15", tileFloor:"#32251B", suiteFloor:"#2B2017", grass:"#345229", grassEdge:"#5A9446", wallTop:"#403024", wallLeft:"#2E2219", wallRight:"#1F1610", glass:"rgba(107,169,232,0.18)", accent:"#7EC068", lampGlow:0.9, screenGlow:0.75, labelBg:"#281E17", labelFg:"#FFFDF8" }
};

const MODEL_COLORS = {
  "Gemini 4 Carbon": { bg: "#3B2818", fg: "#FFFDF8", short: "Carbon" },
  "Gemini 4 Carbon (+ /boost)": { bg: "#9F2B1C", fg: "#FFFDF8", short: "Carbon+" },
  "Gemini 4 Neon": { bg: "#4A7C3A", fg: "#FFFDF8", short: "Neon" },
  "Gemini 4 Argon": { bg: "#3B76BA", fg: "#FFFDF8", short: "Argon" },
  "Gemini 4 Hydrogen": { bg: "#B4690E", fg: "#FFFDF8", short: "Hydrogen" },
  "Orquestador (Sesión)": { bg: "#5C432C", fg: "#FFFDF8", short: "Sesión" }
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
