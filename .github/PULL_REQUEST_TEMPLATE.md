## Type

<!-- one: new feat | refactor | fix | chore -->

- [ ] New feature / Refactor / Bug fix / Chore

## Summary

<!-- One short paragraph: what this PR does and why. -->

## Changelog

<!-- Human-readable, one verb-leading bullet per line. No implementation detail. -->

- Added ...
- Fixed ...

## Semantic layer, guardrails and evaluation

<!-- Changes to semantic/*.yaml, guardrail rules or eval/*.yaml. Write "None" if not applicable. -->

- [ ] Semantic layer change (definitions, synonyms, owners, access)
- [ ] Guardrail change (rules, limits, row policies)
- [ ] `docs/results/eval-planner.json` regenerated with `npm run eval:publish` and `docs/status.md` updated
- [ ] None

## Migration / Env

- [ ] New or renamed env vars (document in `.env.example`)
- [ ] None

## Breaking Changes / Feature Impact

- None

## Version

- [ ] Root `package.json` version bumped: `0.0.0` -> `0.0.0`

## Verification

- [ ] `npm run check` passes (Ruff, Biome, mypy strict, tsc)
- [ ] `npm run test` passes (pytest, Vitest)
- [ ] `npm run build` passes

## Follow-up

<!-- Anything intentionally out of scope. Write "None" if not applicable. -->
