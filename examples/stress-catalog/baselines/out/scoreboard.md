# Stress Baseline Scoreboard

- Cases: 5
- Coverage gaps: 0

| Case | Corrected | Bad | Delta | Coverage Gap | Notes |
| --- | ---: | ---: | ---: | --- | --- |
| Chart label and annotation spacing | 91.73 | 61.73 | 30.00 | no | cassius2 now models explicit chart text-to-mark spacing, so the bad variant should lose score from label and annotation clearance advisories. |
| Utility kanban heading fill and stack spacing | 84.00 | 57.10 | 26.90 | no | cassius2 now distinguishes the tighter eyebrow-to-heading stack in the bad variant from the corrected layout. |
| Shadow DOM lab hero fill | 87.22 | 77.06 | 10.16 | no | This pair measures how much current first-band heuristics respond to a narrow hero in a shadow-DOM page. |
| Editorial hero balance and cover visibility | 97.00 | 66.56 | 30.44 | no | This intentionally creates the reported 30/70 hero split, and cassius2 should now surface both split imbalance and cropped opening media. |
| Commerce PDP hero fill and buy-box slack | 97.00 | 88.13 | 8.87 | no | The current tool should react to hero underfill, but buy-box slack is still mostly a blind spot. |

## Details

### Chart label and annotation spacing

- Id: `chart-dashboard-spacing`
- Corrected score: `91.73`
- Bad score: `61.73`
- Delta: `30.00`
- Coverage gap: `no`
- Expected signals: `chart-label-gap-too-tight, chart-annotation-on-mark`
- Corrected report: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/baselines/out/chart-dashboard-spacing-corrected/report.json`
- Bad report: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/baselines/out/chart-dashboard-spacing-bad/report.json`
- Corrected advisories: `reading-measure-too-wide (1)`
- Bad advisories: `chart-annotation-on-mark (1), chart-label-gap-too-tight (1), reading-measure-too-wide (1)`

### Utility kanban heading fill and stack spacing

- Id: `utility-kanban-density`
- Corrected score: `84.00`
- Bad score: `57.10`
- Delta: `26.90`
- Coverage gap: `no`
- Expected signals: `heading-block-underfilled, hero-band-underfilled, heading-stack-gap-too-tight`
- Corrected report: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/baselines/out/utility-kanban-density-corrected/report.json`
- Bad report: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/baselines/out/utility-kanban-density-bad/report.json`
- Corrected advisories: `heading-stack-gap-too-tight (1), spacing-scale-fragmented (1)`
- Bad advisories: `chrome-overweight (1), heading-stack-gap-too-tight (2), spacing-scale-fragmented (1)`

### Shadow DOM lab hero fill

- Id: `web-components-hero-fill`
- Corrected score: `87.22`
- Bad score: `77.06`
- Delta: `10.16`
- Coverage gap: `no`
- Expected signals: `hero-band-underfilled, headline-measure-too-narrow`
- Corrected report: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/baselines/out/web-components-hero-fill-corrected/report.json`
- Bad report: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/baselines/out/web-components-hero-fill-bad/report.json`
- Corrected advisories: `chrome-overweight (1), spacing-scale-fragmented (1)`
- Bad advisories: `chrome-overweight (1), reading-measure-too-wide (1), spacing-scale-fragmented (1)`

### Editorial hero balance and cover visibility

- Id: `editorial-hero-balance`
- Corrected score: `97.00`
- Bad score: `66.56`
- Delta: `30.44`
- Coverage gap: `no`
- Expected signals: `hero-split-balance, media-cropped-in-opening-band`
- Corrected report: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/baselines/out/editorial-hero-balance-corrected/report.json`
- Bad report: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/baselines/out/editorial-hero-balance-bad/report.json`
- Corrected advisories: `spacing-scale-fragmented (1)`
- Bad advisories: `heading-stack-gap-too-tight (1), hero-split-balance (1), media-cropped-in-opening-band (1)`

### Commerce PDP hero fill and buy-box slack

- Id: `commerce-pdp-slack`
- Corrected score: `97.00`
- Bad score: `88.13`
- Delta: `8.87`
- Coverage gap: `no`
- Expected signals: `hero-band-underfilled, headline-measure-too-narrow, panel-underfilled-vertical`
- Corrected report: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/baselines/out/commerce-pdp-slack-corrected/report.json`
- Bad report: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/baselines/out/commerce-pdp-slack-bad/report.json`
- Corrected advisories: `spacing-scale-fragmented (1)`
- Bad advisories: `heading-block-underfilled (1), spacing-scale-fragmented (1)`

