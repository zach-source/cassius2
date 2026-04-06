from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
import json
from pathlib import Path
import re
from typing import Any

try:
    import yaml
except ImportError:  # pragma: no cover - depends on local environment
    yaml = None


SIGNAL_KEY_RE = re.compile(r"^(advisory:[a-z0-9-]+|blocking:[a-z0-9-]+:[a-z0-9-]+)$")


@dataclass(slots=True, frozen=True)
class VariantConfig:
    css_append: str = ""
    replacements: tuple[tuple[str, str], ...] = ()


def signal_key_for_advisory(advisory: dict[str, Any]) -> str:
    return f"advisory:{str(advisory.get('kind') or 'unknown')}"


def signal_key_for_target(target: dict[str, Any]) -> str:
    expectation_kind = str(target.get("expectation_kind") or "unknown")
    failure_code = str(target.get("failure_code") or "unknown")
    return f"blocking:{expectation_kind}:{failure_code}"


def extract_report_signals(report: dict[str, Any]) -> set[str]:
    signals: set[str] = set()
    for advisory in report.get("advisories", []) or []:
        if isinstance(advisory, dict):
            signals.add(signal_key_for_advisory(advisory))
    for target in report.get("repair_targets", []) or []:
        if isinstance(target, dict):
            signals.add(signal_key_for_target(target))
    return signals


def validate_signal_key(value: str) -> str:
    if not SIGNAL_KEY_RE.match(value):
        raise ValueError(f"invalid calibration signal key `{value}`")
    return value


def load_calibration_manifest(path: str | Path) -> list[dict[str, Any]]:
    if yaml is None:
        raise RuntimeError("PyYAML is required to load calibration manifests. Install with `pip install -e .`.")
    source_path = Path(path).resolve()
    payload = yaml.safe_load(source_path.read_text()) or []
    if not isinstance(payload, list) or not payload:
        raise ValueError("calibration manifest must be a non-empty list")
    cases: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for item in payload:
        if not isinstance(item, dict):
            raise ValueError("each calibration case must be a mapping")
        case_id = item.get("id")
        if not isinstance(case_id, str) or not case_id.strip():
            raise ValueError("each calibration case must define non-empty string `id`")
        if case_id in seen_ids:
            raise ValueError(f"duplicate calibration case id `{case_id}`")
        seen_ids.add(case_id)
        has_source_page = "source_page" in item
        has_source_snapshot = "source_snapshot" in item
        if has_source_page == has_source_snapshot:
            raise ValueError(
                f"calibration case `{case_id}` must define exactly one of `source_page` or `source_snapshot`"
            )
        rules = item.get("rules")
        if not isinstance(rules, str) or not rules.strip():
            raise ValueError(f"calibration case `{case_id}` must define non-empty string `rules`")
        check = item.get("check")
        if not isinstance(check, dict):
            raise ValueError(f"calibration case `{case_id}` must define mapping `check`")
        expected_present = _signal_list(item.get("expected_present"), field_name="expected_present", case_id=case_id)
        expected_absent = _signal_list(item.get("expected_absent"), field_name="expected_absent", case_id=case_id)
        overlap = sorted(set(expected_present) & set(expected_absent))
        if overlap:
            raise ValueError(
                f"calibration case `{case_id}` lists the same signal in expected_present and expected_absent: {', '.join(overlap)}"
            )
        cases.append(
            {
                **item,
                "id": case_id,
                "title": str(item.get("title") or case_id),
                "manifest_path": str(source_path),
                "manifest_dir": str(source_path.parent),
                "expected_present": expected_present,
                "expected_absent": expected_absent,
            }
        )
    return cases


def parse_variant_config(payload: dict[str, Any] | None) -> VariantConfig:
    payload = payload or {}
    if not isinstance(payload, dict):
        raise ValueError("variant config must be a mapping")
    css_append = str(payload.get("css_append", ""))
    replacements: list[tuple[str, str]] = []
    for item in payload.get("replacements", []) or []:
        if not isinstance(item, dict) or "old" not in item or "new" not in item:
            raise ValueError(f"invalid replacement entry: {item!r}")
        replacements.append((str(item["old"]), str(item["new"])))
    return VariantConfig(css_append=css_append, replacements=tuple(replacements))


def apply_variant(source: str, config: VariantConfig) -> str:
    content = source
    for old, new in config.replacements:
        if old not in content:
            raise ValueError(f"replacement target not found: {old[:80]!r}")
        content = content.replace(old, new, 1)
    if config.css_append.strip():
        marker = "</style>"
        if marker not in content:
            raise ValueError("page is missing </style> for css injection")
        content = content.replace(marker, f"\n{config.css_append.rstrip()}\n{marker}", 1)
    return content


def write_variant_page(case: dict[str, Any], *, out_root: Path) -> Path:
    source_page = case.get("source_page")
    if not isinstance(source_page, str):
        raise ValueError("write_variant_page requires `source_page`")
    source_path = resolve_manifest_path(case, source_page)
    content = source_path.read_text()
    variant = parse_variant_config(case.get("variant"))
    destination = out_root / "generated" / f"{case['id']}.html"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(apply_variant(content, variant))
    return destination


def resolve_manifest_path(case: dict[str, Any], target: str) -> Path:
    path = Path(target)
    if path.is_absolute():
        return path
    return (Path(str(case["manifest_dir"])) / path).resolve()


def summarize_case_signals(
    case: dict[str, Any],
    *,
    actual_signals: set[str],
    report_path: Path,
) -> dict[str, Any]:
    expected_present = list(case.get("expected_present", []))
    expected_absent = list(case.get("expected_absent", []))
    missing = sorted(signal for signal in expected_present if signal not in actual_signals)
    unexpected = sorted(signal for signal in expected_absent if signal in actual_signals)
    return {
        "id": case["id"],
        "title": case["title"],
        "report_path": str(report_path.resolve()),
        "actual_signals": sorted(actual_signals),
        "expected_present": expected_present,
        "expected_absent": expected_absent,
        "missing_expected": missing,
        "unexpected_present": unexpected,
        "ok": not missing and not unexpected,
    }


def build_calibration_summary(cases: list[dict[str, Any]]) -> dict[str, Any]:
    per_signal: dict[str, dict[str, Any]] = defaultdict(
        lambda: {"tp": 0, "fp": 0, "fn": 0, "sample_count": 0, "signal_key": None}
    )
    blocking_totals = {"tp": 0, "fp": 0, "fn": 0, "sample_count": 0}
    advisory_totals = {"tp": 0, "fp": 0, "fn": 0, "sample_count": 0}

    for case in cases:
        actual_signals = set(case.get("actual_signals", []))
        for signal in case.get("expected_present", []):
            item = per_signal[signal]
            item["signal_key"] = signal
            item["sample_count"] += 1
            if signal in actual_signals:
                item["tp"] += 1
            else:
                item["fn"] += 1
        for signal in case.get("expected_absent", []):
            item = per_signal[signal]
            item["signal_key"] = signal
            item["sample_count"] += 1
            if signal in actual_signals:
                item["fp"] += 1

    signal_rows: list[dict[str, Any]] = []
    for signal, item in sorted(per_signal.items()):
        tp = int(item["tp"])
        fp = int(item["fp"])
        fn = int(item["fn"])
        sample_count = int(item["sample_count"])
        precision = 1.0 if tp + fp == 0 else tp / (tp + fp)
        recall = 1.0 if tp + fn == 0 else tp / (tp + fn)
        row = {
            "signal_key": signal,
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "precision": round(precision, 3),
            "recall": round(recall, 3),
            "sample_count": sample_count,
        }
        signal_rows.append(row)
        bucket = advisory_totals if signal.startswith("advisory:") else blocking_totals
        bucket["tp"] += tp
        bucket["fp"] += fp
        bucket["fn"] += fn
        bucket["sample_count"] += sample_count

    return {
        "signals": signal_rows,
        "surfaces": {
            "advisory": _surface_summary(advisory_totals),
            "blocking": _surface_summary(blocking_totals),
        },
        "summary": {
            "case_count": len(cases),
            "signal_count": len(signal_rows),
            "failed_case_count": sum(1 for case in cases if not case.get("ok", False)),
        },
    }


def render_calibration_markdown(payload: dict[str, Any]) -> str:
    lines = [
        "# cassius2 Calibration Report",
        "",
        f"- Cases: {payload['summary']['case_count']}",
        f"- Signals: {payload['summary']['signal_count']}",
        f"- Failed cases: {payload['summary']['failed_case_count']}",
        "",
        "## Surface Summary",
        "",
    ]
    for surface_name, surface in payload.get("surfaces", {}).items():
        lines.append(
            f"- `{surface_name}`: precision `{surface['precision']:.3f}`, recall `{surface['recall']:.3f}`, "
            f"tp `{surface['tp']}`, fp `{surface['fp']}`, fn `{surface['fn']}`, samples `{surface['sample_count']}`"
        )
    lines.extend(
        [
            "",
            "## Signals",
            "",
            "| Signal | TP | FP | FN | Precision | Recall | Samples |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for signal in payload.get("signals", []):
        lines.append(
            f"| `{signal['signal_key']}` | {signal['tp']} | {signal['fp']} | {signal['fn']} | "
            f"{signal['precision']:.3f} | {signal['recall']:.3f} | {signal['sample_count']} |"
        )
    lines.extend(["", "## Cases", ""])
    for case in payload.get("cases", []):
        lines.append(f"### {case['title']}")
        lines.append("")
        lines.append(f"- Id: `{case['id']}`")
        lines.append(f"- Report: `{case['report_path']}`")
        lines.append(f"- Status: `{'ok' if case['ok'] else 'failed'}`")
        lines.append(f"- Missing expected: `{', '.join(case['missing_expected']) or 'none'}`")
        lines.append(f"- Unexpected present: `{', '.join(case['unexpected_present']) or 'none'}`")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def load_calibration_reference(repo_root: Path) -> dict[str, Any] | None:
    path = repo_root / "examples" / "stress-catalog" / "calibration" / "out" / "calibration.json"
    if not path.exists():
        return None
    payload = json.loads(path.read_text())
    if not isinstance(payload, dict):
        return None
    return payload


def trust_metadata_for_signal(signal_key: str, calibration: dict[str, Any] | None) -> dict[str, Any] | None:
    if calibration is None:
        return None
    signals = calibration.get("signals")
    if not isinstance(signals, list):
        return None
    for item in signals:
        if not isinstance(item, dict) or item.get("signal_key") != signal_key:
            continue
        precision = float(item.get("precision", 0.0))
        recall = float(item.get("recall", 0.0))
        sample_count = int(item.get("sample_count", 0))
        trust_level = "watch"
        if sample_count >= 4 and precision >= 0.9 and recall >= 0.8:
            trust_level = "high"
        elif sample_count >= 2 and precision >= 0.75 and recall >= 0.6:
            trust_level = "medium"
        return {
            "signal_key": signal_key,
            "calibration_precision": round(precision, 3),
            "calibration_recall": round(recall, 3),
            "calibration_sample_count": sample_count,
            "trust_level": trust_level,
        }
    return None


def _signal_list(value: Any, *, field_name: str, case_id: str) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, list):
        raise ValueError(f"calibration case `{case_id}` field `{field_name}` must be a list")
    result: list[str] = []
    for item in value:
        if not isinstance(item, str):
            raise ValueError(f"calibration case `{case_id}` field `{field_name}` must contain strings")
        result.append(validate_signal_key(item.strip()))
    return result


def _surface_summary(totals: dict[str, int]) -> dict[str, Any]:
    tp = int(totals["tp"])
    fp = int(totals["fp"])
    fn = int(totals["fn"])
    sample_count = int(totals["sample_count"])
    precision = 1.0 if tp + fp == 0 else tp / (tp + fp)
    recall = 1.0 if tp + fn == 0 else tp / (tp + fn)
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "sample_count": sample_count,
        "precision": round(precision, 3),
        "recall": round(recall, 3),
    }
