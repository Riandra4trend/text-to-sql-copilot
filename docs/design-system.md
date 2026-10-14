# Design system: Analyst paper

Quiet and data-first, like an analyst's working paper. Warm paper and ink keep the table, the chart and the SQL in front; indigo marks the next action and the selected answer; amber is kept for guardrails, the moments when the system changed or refused something; red is kept for failures. The people using it are business users who must trust a number before they forward it, branch and regional managers who see only their own branches, and analysts who will read the SQL behind every figure, so nothing decorative competes with the data and every statement about the data is visible.

The tokens live in code: CSS custom properties in `web/src/styles/tokens.css`, mirrored for tests in `web/src/theme/tokens.ts`. `web/src/theme/tokens.test.ts` checks that every palette and chart colour exists as a variable, that 22 text pairs used by the interface meet WCAG AA, that every chart series clears 3:1 against the panel, and that amber text stays off the code background, where it would fail.

## Colour

| Token | Hex | Role |
| --- | --- | --- |
| `--color-paper` | `#fbfaf7` | Page background, the "paper" the workspace sits on |
| `--color-sheet` | `#ffffff` | Panels, tables, cards and the chart ground |
| `--color-sunken` | `#f4f2ed` | SQL, table headers, chips and the tab track |
| `--color-rule` / `--color-rule-strong` | `#e6e2d9` / `#d2ccbf` | Hairlines between rows and around panels; input borders |
| `--color-ink` | `#1f2328` | Text, figures, SQL identifiers |
| `--color-muted` | `#59636e` | Secondary text, axis labels, lineage notes, SQL comments |
| `--color-accent` | `#4338ca` | Indigo: primary actions, links, focus ring, the active navigation item, the planner badge, SQL keywords |
| `--color-guardrail` | `#b45309` | Amber: guardrail notices, lines the guardrails added to SQL, scoped answers, refused statements, restricted columns |
| `--color-error` | `#b42318` | Failed queries and errors, always with a text label |
| `--color-pass` | `#17703f` | Passed checks and correct evaluation cases, always with a text label |

Soft tints (`-soft`: `#eef0fd`, `#fdf3e5`, `#fdecea`, `#e7f4ec`) back pills, notices, highlighted SQL lines and the active navigation item; each tone reads on its own tint at 4.5 or more.

Charts use the colour-blind-safe Okabe-Ito palette (`--chart-*`), led by blue `#0072b2`, vermillion `#d55e00`, bluish green `#009e73` and reddish purple `#cc79a7`, which keep at least 3:1 against white (5.19, 3.87, 3.42 and 3.06). Orange `#e69f00`, sky blue `#56b4e9` and yellow `#f0e442` fall below 3:1 on white, so they are defined but not used for marks on the panel. Bars are blue; in the evaluation chart green means correct and vermillion means a wrong result, both labelled with counts.

SQL highlighting on the sunken background: keywords indigo `#4338ca` (7.06), functions purple `#7e22ce` (6.24), strings green `#0f6b4b` (5.82), numbers rust `#a1430b` (5.65), comments muted grey (5.46), everything else ink.

Measured text contrast: ink on paper 15.13, on white 15.80, on the code background 14.12; muted on paper 5.86, on white 6.11; indigo on white 7.90, white on indigo 7.90; amber on white 5.02, on paper 4.81, on its tint 4.57; red on white 6.57, on its tint 5.75; green on white 6.13, on its tint 5.41. Amber on the code background is 4.49, below AA, which is why lines the guardrails added are marked with an amber rule and tint while their text stays ink.

## Typography

IBM Plex Sans for the interface, headlines, explanations and table text; IBM Plex Mono for SQL, measure and column names, figures in tables, KPI values, axis labels and identifiers, so code and prose never blur and numbers line up. Both are bundled through `@fontsource` packages (400, 500 and 600 for Sans; 400 and 500 for Mono), with no font CDN. Sizes: 12, 13, 14, 16, 20 and 26 px (`--text-xs` to `--text-2xl`); SQL is 12.5 px at 1.6 line height. Numbers in tables use tabular figures and are right-aligned.

## Spacing, radii and elevation

Spacing on a 4 px base: 4, 8, 12, 16, 24, 32 and 48 px (`--space-1` to `--space-7`). Radii: 4 px for chips and inputs, 6 px for buttons and controls, 10 px for panels, full round for pills. Panels sit on a hairline with a barely visible shadow (`--shadow-1`); only the sticky top bar floats.

## Components

An in-house set over the tokens, with CSS modules and no UI library:

- `Panel`, `PageHeader`, `Pill` (with a dot and a text label in five tones), `KpiTile`, `StatePanel` and `LoadingState` (`web/src/components/`)
- `ResultTable`: sticky header, mono right-aligned numbers, scroll inside the panel
- `BarChart` and `LineChart`: plain SVG laid out at the container's measured width, every bar and the last point of every line labelled with its value, series named at the line's end
- `SqlView`: highlighted SQL with line numbers; lines the guardrails added (row scope, LIMIT) carry an amber rule and tint and a legend. `SqlEditor`: a textarea over a highlighted mirror, with Check and Run
- `CheckResult` and `ViolationList`: what a check would run, or each refused rule with its subject
- Workspace (`web/src/pages/workspace/`): the question bar with example chips, the answer summary (headline, provenance badge, scope, rows, time), chart, result table, explanation, the SQL panel, guardrail notices, model attempts, lineage with owners and formulas, and the pipeline trace with timings and BM25 scores. A refusal card tells what happened: why the planner handed over, which model wrote the SQL from which slice, and that refusals are final
- Semantic model: the ERD drawn from the API (facts with an indigo header, dimensions with a sunken one, PK and FK markers, crow's feet for many-to-one joins, RLS marks on scoped tables, restricted columns in amber with a lock), and glossaries of measures, dimensions and resolved periods
- Guardrails: limits, a live check of sample attacks as the selected persona, the checks in order, roles with hidden columns and measures, and the row policies
- Evaluation: headline rates with their counts, results by category, the guardrail cases and every question with its outcome

## Accessibility rules

- Every text pair meets WCAG AA, tested in code; amber text never sits on the code background
- Status is never colour alone: pills have text, notices name their rule, injected SQL lines have a legend and a tooltip, chart values are printed, evaluation bars are labelled with counts, and restricted columns carry a lock
- Charts and the ERD are `role="img"` with an accessible name and titles on every mark; tables have captions or headers with scope
- Focus is visible everywhere (`--focus-ring`); the question box submits with Enter and keeps Shift+Enter for a new line; tabs use `role="tab"` and `aria-selected`
- The skeleton shimmer stops under `prefers-reduced-motion`
- Layouts work from 390 px phones to 1440 px desktops without horizontal page scroll: the navigation becomes a scrolling top bar, the two answer columns stack, wide tables and SQL scroll inside their panels, and charts relayout at the measured width instead of shrinking their text
- The interface speaks Indonesian or English (`ID` / `EN` toggle); answers follow the language of the question

## Why it fits

Analysts and managers read numbers on ordinary office screens and often paste them into reports, so a light, low-chroma page with strong ink and mono figures reads better than a dark dashboard. Indigo is reserved for action and for answers compiled from governed definitions, so the trustworthy path is visually distinct. Amber belongs to the guardrails because users must notice when the system changed their question (a branch scope, a row cap) or refused it; red is kept for genuine failures. Showing the SQL, the definitions and their owners on every answer is the design's main promise: a number is only useful when the reader can see where it came from.
