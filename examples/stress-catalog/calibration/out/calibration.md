# cassius2 Calibration Report

- Cases: 9
- Signals: 8
- Failed cases: 0

## Surface Summary

- `advisory`: precision `1.000`, recall `1.000`, tp `5`, fp `0`, fn `0`, samples `11`
- `blocking`: precision `1.000`, recall `1.000`, tp `1`, fp `0`, fn `0`, samples `4`

## Signals

| Signal | TP | FP | FN | Precision | Recall | Samples |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `advisory:chart-annotation-on-mark` | 1 | 0 | 0 | 1.000 | 1.000 | 2 |
| `advisory:chart-label-gap-too-tight` | 1 | 0 | 0 | 1.000 | 1.000 | 2 |
| `advisory:heading-stack-gap-too-tight` | 1 | 0 | 0 | 1.000 | 1.000 | 2 |
| `advisory:hero-split-balance` | 1 | 0 | 0 | 1.000 | 1.000 | 2 |
| `advisory:media-cropped-in-opening-band` | 1 | 0 | 0 | 1.000 | 1.000 | 2 |
| `advisory:working-surface-below-fold` | 0 | 0 | 0 | 1.000 | 1.000 | 1 |
| `blocking:app-state-equals:app-state-mismatch` | 1 | 0 | 0 | 1.000 | 1.000 | 2 |
| `blocking:app-state-equals:app-state-unavailable` | 0 | 0 | 0 | 1.000 | 1.000 | 2 |

## Cases

### Chart spacing stays quiet on the corrected dashboard.

- Id: `chart-dashboard-spacing-clean`
- Report: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/calibration/out/cases/chart-dashboard-spacing-clean/report.json`
- Status: `ok`
- Missing expected: `none`
- Unexpected present: `none`

### Chart spacing advisories fire on the compressed dashboard.

- Id: `chart-dashboard-spacing-bad`
- Report: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/calibration/out/cases/chart-dashboard-spacing-bad/report.json`
- Status: `ok`
- Missing expected: `none`
- Unexpected present: `none`

### Utility kanban keeps the eyebrow-to-heading stack quiet when corrected.

- Id: `utility-kanban-clean`
- Report: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/calibration/out/cases/utility-kanban-clean/report.json`
- Status: `ok`
- Missing expected: `none`
- Unexpected present: `none`

### Utility kanban flags the eyebrow-to-heading stack when it collapses.

- Id: `utility-kanban-bad`
- Report: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/calibration/out/cases/utility-kanban-bad/report.json`
- Status: `ok`
- Missing expected: `none`
- Unexpected present: `none`

### Editorial hero balance stays quiet on the corrected layout.

- Id: `editorial-hero-balance-clean`
- Report: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/calibration/out/cases/editorial-hero-balance-clean/report.json`
- Status: `ok`
- Missing expected: `none`
- Unexpected present: `none`

### Editorial hero balance and media visibility fire on the narrow split.

- Id: `editorial-hero-balance-bad`
- Report: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/calibration/out/cases/editorial-hero-balance-bad/report.json`
- Status: `ok`
- Missing expected: `none`
- Unexpected present: `none`

### Explicit bridge state passes when the verifier state matches the UI.

- Id: `state-bridge-clean`
- Report: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/calibration/out/cases/state-bridge-clean/report.json`
- Status: `ok`
- Missing expected: `none`
- Unexpected present: `none`

### Explicit bridge state fails when the verifier state disagrees with the UI.

- Id: `state-bridge-bad`
- Report: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/calibration/out/cases/state-bridge-bad/report.json`
- Status: `ok`
- Missing expected: `none`
- Unexpected present: `none`

### Ordinary rules stay quiet when no bridge is present.

- Id: `no-bridge-fallback`
- Report: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/calibration/out/cases/no-bridge-fallback/report.json`
- Status: `ok`
- Missing expected: `none`
- Unexpected present: `none`
