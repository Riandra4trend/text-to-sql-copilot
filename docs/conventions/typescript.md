# TypeScript conventions

These rules come from the shared engineering standard, adapted to this workspace (React 19, Vite, react-router, TanStack Query, Vitest, Biome). They apply to every `.ts` and `.tsx` file in `web/`, scripts and tests included. Read the whole file before writing code and again before calling the work done; the rule most often missed on the second pass is **no plain strings**.

## Component signature

```tsx
const WorkspacePage: FC = (): ReactElement => { ... };

export const AnswerSummary: FC<TAnswerSummaryProps> = (props): ReactElement => { ... };
```

- The const carries `FC`, or `FC<TProps>` when the component takes props, and the return type `ReactElement` is written out
- Props are never destructured in the parameter list; they are read as `props.x`
- One component per file. A page keeps its private pieces beside it in `_components/`, `_hooks/`, `_utils/` and `_constants/`; anything two pages use moves to `web/src/components/` or `web/src/lib/`

## Arrow functions only

Every function is an arrow function assigned to a `const`: components, hooks, helpers, tests and scripts. The `function` keyword is not used. Error classes are the one place `class` appears (`EApiError`).

## No plain strings

- **User-facing copy** (labels, status text, error messages, empty states, button text) lives in `web/src/messages/<feature>/message.ts` as one `SCREAMING_SNAKE` object with an `en` and an `id` half. The `id` half is typed `Record<keyof typeof EN, string>`, so a missing translation fails the type check. Components read it through `useCopy(MESSAGE)`, which picks the interface language
- **Domain keys and enum-like values** (provenance, chart kinds, value formats, outcomes, error codes, notice codes, routes, API paths, headers, query keys, storage keys) live in `web/src/shared/` as `as const` objects with the union type derived from them; every call site references the constant, `match(...).with(...)` arms included
- **Separators and units** that are not words (`·`, `/`, `Rp`, `ms`) are named constants in `web/src/shared/text.ts` or beside their formatter
- **Exempt**: CSS module class names, SVG attribute syntax and test fixture data

## Page state

A page hook returns a union keyed by `VIEW` (`web/src/shared/view.ts`): `{ view: READY, ... }`, `{ view: ERROR, error, retry }`, `{ view: LOADING }` and, for the workspace, `{ view: IDLE }`. The page renders it with `match(state).with({ view: VIEW.READY }, ...)...exhaustive()`.

## File size

200 lines at most per file, stylesheets included. Split by responsibility, not by chopping a file in half.

## Logic apart from UI

Components render and nothing else. Data fetching, mutations, derived state and business logic live in a hook (`_hooks/use-*.ts`) or a plain module (`_utils/*.ts`, `web/src/lib/`), never inline in JSX. Charts lay themselves out from a measured width (`components/charts/use-width.ts`), with the drawing maths in the component and data shaping in `_utils/chart-data.ts`.

## No comments

Code has to read clearly enough that a comment adds nothing. A genuine external constraint belongs in the pull request description or the docs.

## Naming

- `T` for every `type` alias, object shapes included: `TAnswer`, `TSqlPanelProps`
- `I` only for a literal `interface`, which this app does not need
- `E` for enums and error classes: `EApiError`

No inline object types on parameters or props: an input shape is a named type, and API shapes come from `web/src/shared/types/`, which mirror the API responses.

## Conditionals and collections

- `ts-pattern` replaces `if`/`else` chains, `switch` and nested ternaries; use `.exhaustive()` unless a fallback is intentional. A plain ternary for one true/false branch and a single guard `if` are fine
- `@mobily/ts-belt` (`A`, `D`) replaces native array and object methods (`A.map`, `A.filter`, `A.getIndexBy`, `D.get`). ts-belt's `Option` includes `null`, so convert with `?? undefined` where a type expects `undefined`. Native syntax is fine where ts-belt has no equivalent: literals, spread, destructuring, `String.prototype` methods, `matchAll`

## Explicit return types

Every function, arrow function and method declares its return type, tests included (`(): void =>` for `describe` and `it` callbacks).

## Logging and errors

- Log through `web/src/lib/logger.ts` with an event name from `LOG_EVENT` and fields, never `console` directly. Lines are JSON with the service and the version; values under sensitive keys (tokens, e-mail, phone, questions, SQL) are masked, and e-mail addresses, phone numbers and bearer tokens are scrubbed from text
- API failures are `EApiError` values with a stable `code`, the status and the server's `request_id`. Show the copy for the code from `ERROR_MESSAGE` and, for a server error, the request id as the reference. Never show an exception message verbatim

## Formatting and lint

Biome formats and lints everything under `web/src`, `web/scripts` and `web/vite.config.ts` (tabs, double quotes, line width 110, recommended rules, `noConsole`, `useBlockStatements`, `noNonNullAssertion`, `useArrowFunction`). `npm run lint:web` runs it and `npm run typecheck` runs the strict `tsc` checks for the app and the Node tooling.

## No em dashes

The em dash (U+2014) and the en dash (U+2013) are not used anywhere, as characters or as escapes: not in code, copy, comments, tests or fixtures, and no lookalike glyph stands in for them. A range in copy is written with a word ("to", "sampai").
