---
version: 1
slug: "frontend-src-app-tsx"
primary_target: "frontend/src/App.tsx"
related_targets: []
---

# Dashboard (frontend/src/App.tsx)

Scope: the single-page dashboard of the Organizador de Gastos. Mode: Operate.
Audience: Henrique alone, sporadic visits; job: import CSVs, read the month, fix categories, check recurring charges.
Constraints: keep services/api.ts and types.ts; no new dependency without approval; pt-BR copy; real data never leaves the machine.

## Direction contract

THESIS: The user's own reference image, built faithfully: a navy glass finance dashboard lit by blue and violet light. It refuses inventing a different arrangement; the reference sets layout, palette and finish.
OWN-WORLD: Deep navy ground (#0b1236) with blurred diagonal blue/violet light bands; one large glass frame holding a glass sidebar and glass panels (light-to-clear fill, light hairline border, bright top edge, 18px radius); white ink, lavender secondary; lavender area chart; blue/cyan/green/violet category bars; light glass primary button.
STORY: Henrique opens it, reads the month in the four KPIs and the monthly chart, sees the latest transactions and where the money went by category, imports new CSVs from the banner, and fixes a category in the table with instant feedback.
FIRST VIEWPORT: Sidebar left (logo, Início, Categorias, Recorrentes, Transações, Importar; month selector card at the bottom). Right: greeting "Olá, Henrique!" with subtitle, search pill, bell, avatar; four KPI cards with corner sparklines; monthly chart (2/3) with 3M/6M/1A/Tudo pills beside Últimas transações (1/3); categories with bars beside the import banner with light waves.
FORM: user-supplied reference image (supersedes the canon pick); seed: f0311b2b0aad65b2. Signature motion: panels settle in sequence out of a blur, KPI numbers count up, sparklines draw, bars grow, banner waves breathe, corrected row pulses; all off under prefers-reduced-motion.
FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
