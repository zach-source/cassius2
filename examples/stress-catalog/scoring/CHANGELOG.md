# Scoring Changelog

## Revision 1

- Locked the scoring inputs used by the Saaspo-inspired score topology.
- Added governance checks for protected scoring files, required examples, required baseline cases, and minimum bad-vs-corrected score deltas.
- Established the anti-gaming rule: score changes must be explicit, justified, and accompanied by a governance update instead of being smuggled in as quieter penalties or easier example coverage.

## Revision 2

- Added explicit scoring penalties for design-system advisory families so config-aware drift findings carry the same score pressure as the heuristic advisories they replace.
- Kept score governance explicit by revising the protected scoring files and changelog together with the topology update.
