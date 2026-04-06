from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:  # pragma: no cover - depends on local environment
    yaml = None


@dataclass(slots=True, frozen=True)
class Query:
    pass


@dataclass(slots=True, frozen=True)
class CssQuery(Query):
    selector: str
    pierce_shadow: bool = False


@dataclass(slots=True, frozen=True)
class RoleQuery(Query):
    role: str
    name: str | None = None
    name_match: str = "exact"


@dataclass(slots=True, frozen=True)
class TextQuery(Query):
    text: str
    match: str = "contains"


@dataclass(slots=True, frozen=True)
class WithinQuery(Query):
    scope: Query
    query: Query


@dataclass(slots=True, frozen=True)
class AllQuery(Query):
    queries: tuple[Query, ...]


@dataclass(slots=True, frozen=True)
class AnyQuery(Query):
    queries: tuple[Query, ...]


@dataclass(slots=True, frozen=True)
class NotQuery(Query):
    query: Query


@dataclass(slots=True, frozen=True)
class Expectation:
    kind: str
    against: Query | None = None
    full: bool = False
    path: str | None = None
    width: float | None = None
    height: float | None = None
    threshold: float | None = None
    name: str | None = None
    value: Any = None
    equals: int | None = None
    at_least: int | None = None
    at_most: int | None = None


@dataclass(slots=True, frozen=True)
class ScenarioStep:
    kind: str
    query: Query | None = None
    text: str | None = None
    value: str | None = None
    key: str | None = None
    timeout_ms: int | None = None
    state: str | None = None
    clear: bool = True


@dataclass(slots=True, frozen=True)
class Scenario:
    scenario_id: str
    steps: tuple[ScenarioStep, ...]
    description: str | None = None


@dataclass(slots=True, frozen=True)
class ContractImport:
    path: str


@dataclass(slots=True, frozen=True)
class ContractHost:
    host_id: str
    url: str | None = None
    path: str | None = None


@dataclass(slots=True, frozen=True)
class Rule:
    rule_id: str
    query: Query
    expectations: tuple[Expectation, ...]
    description: str | None = None
    component: Query | None = None
    optional: bool = False
    scenario: str = "initial"
    evaluation_mode: str = "snapshot"
    origin: str = "page"
    component_id: str | None = None
    contract_path: str | None = None
    host_id: str | None = None
    root_query: Query | None = None


@dataclass(slots=True, frozen=True)
class Ruleset:
    version: int
    rules: tuple[Rule, ...]
    scenarios: tuple[Scenario, ...] = ()
    imports: tuple[ContractImport, ...] = ()
    source_path: str | None = None


@dataclass(slots=True, frozen=True)
class ComponentContract:
    version: int
    component_id: str
    root: Query
    rules: tuple[Rule, ...]
    scenarios: tuple[Scenario, ...] = ()
    hosts: tuple[ContractHost, ...] = ()
    description: str | None = None
    source_path: str | None = None

LIVE_EXPECTATION_KINDS = {"focus-sequence", "reachable", "image-loaded", "image-scale-at-most"}
LEGACY_EXPECTATION_ALIASES = {
    "fully-visible": "visible",
    "no-overflow": "no-overflow-x",
    "non-overlap": "no-overlap",
    "paint-order-precedence": "paint-order",
    "unoccluded": "not-occluded",
    "focus-order": "tab-order",
}
SUPPORTED_EXPECTATION_KINDS = {
    "visible",
    "in-viewport",
    "fully-in-viewport",
    "no-overflow-x",
    "no-overlap",
    "min-size",
    "not-occluded",
    "paint-order",
    "tab-order",
    "focus-sequence",
    "count",
    "attr-equals",
    "text-contains",
    "value-equals",
    "app-state-equals",
    "reachable",
    "text-wraps",
    "chart-readable",
    "image-loaded",
    "image-scale-at-most",
}
SCENARIO_STEP_KINDS = {
    "click",
    "type",
    "select",
    "press",
    "wait-for",
    "scroll-into-view",
}


def load_ruleset(path: str | Path) -> Ruleset:
    if yaml is None:
        raise RuntimeError("PyYAML is required to load YAML rulesets. Install with `pip install -e .`.")
    source_path = Path(path).resolve()
    payload = yaml.safe_load(source_path.read_text())
    parsed = parse_ruleset(payload)
    return _resolve_ruleset_imports(parsed, source_path=source_path)


def load_component_contract(path: str | Path) -> ComponentContract:
    if yaml is None:
        raise RuntimeError("PyYAML is required to load YAML contracts. Install with `pip install -e .`.")
    source_path = Path(path).resolve()
    payload = yaml.safe_load(source_path.read_text())
    contract = parse_component_contract(payload)
    return ComponentContract(
        version=contract.version,
        component_id=contract.component_id,
        root=contract.root,
        rules=contract.rules,
        scenarios=contract.scenarios,
        hosts=contract.hosts,
        description=contract.description,
        source_path=str(source_path),
    )


def parse_ruleset(payload: dict[str, Any]) -> Ruleset:
    if not isinstance(payload, dict):
        raise ValueError("ruleset payload must be a mapping")

    version = payload.get("version", 1)
    raw_rules = payload.get("rules")
    raw_scenarios = payload.get("scenarios")
    raw_imports = payload.get("imports", [])
    if not isinstance(version, int) or version <= 0:
        raise ValueError("ruleset version must be a positive integer")
    if not isinstance(raw_rules, list) or not raw_rules:
        raise ValueError("ruleset must define a non-empty `rules` list")
    if raw_scenarios is not None and version < 2:
        raise ValueError("scenario-enabled rulesets require version 2")
    if not isinstance(raw_imports, list):
        raise ValueError("ruleset `imports` must be a list when present")

    scenarios = [Scenario(scenario_id="initial", steps=())]
    if raw_scenarios is not None:
        if not isinstance(raw_scenarios, list):
            raise ValueError("ruleset `scenarios` must be a list")
        seen_ids = {"initial"}
        for raw_scenario in raw_scenarios:
            scenario = parse_scenario(raw_scenario)
            if scenario.scenario_id in seen_ids:
                raise ValueError(f"duplicate scenario id `{scenario.scenario_id}`")
            seen_ids.add(scenario.scenario_id)
            scenarios.append(scenario)
    available_scenarios = {scenario.scenario_id for scenario in scenarios}

    return Ruleset(
        version=version,
        rules=tuple(
            parse_rule(
                raw_rule,
                available_scenarios=available_scenarios,
                ruleset_version=version,
            )
            for raw_rule in raw_rules
        ),
        scenarios=tuple(scenarios),
        imports=tuple(parse_contract_import(item) for item in raw_imports),
    )


def parse_component_contract(payload: dict[str, Any]) -> ComponentContract:
    if not isinstance(payload, dict):
        raise ValueError("component contract payload must be a mapping")

    version = payload.get("version", 3)
    component_id = payload.get("component_id")
    raw_root = payload.get("root")
    raw_rules = payload.get("rules")
    raw_scenarios = payload.get("scenarios")
    raw_hosts = payload.get("hosts", [])

    if not isinstance(version, int) or version <= 0:
        raise ValueError("component contract version must be a positive integer")
    if not isinstance(component_id, str) or not component_id.strip():
        raise ValueError("component contract must define non-empty string `component_id`")
    if raw_root is None:
        raise ValueError("component contract must define `root`")
    if not isinstance(raw_rules, list) or not raw_rules:
        raise ValueError("component contract must define a non-empty `rules` list")
    if raw_scenarios is not None and version < 2:
        raise ValueError("scenario-enabled contracts require version 2")
    if not isinstance(raw_hosts, list):
        raise ValueError("component contract `hosts` must be a list when present")

    scenarios = [Scenario(scenario_id="initial", steps=())]
    if raw_scenarios is not None:
        seen_ids = {"initial"}
        for raw_scenario in raw_scenarios:
            scenario = parse_scenario(raw_scenario)
            if scenario.scenario_id in seen_ids:
                raise ValueError(f"duplicate scenario id `{scenario.scenario_id}`")
            seen_ids.add(scenario.scenario_id)
            scenarios.append(scenario)
    available_scenarios = {scenario.scenario_id for scenario in scenarios}

    return ComponentContract(
        version=version,
        component_id=component_id.strip(),
        root=parse_query(raw_root),
        rules=tuple(
            parse_rule(
                raw_rule,
                available_scenarios=available_scenarios,
                ruleset_version=version,
            )
            for raw_rule in raw_rules
        ),
        scenarios=tuple(scenarios),
        hosts=tuple(parse_contract_host(item) for item in raw_hosts),
        description=payload.get("description"),
    )


def parse_scenario(payload: dict[str, Any]) -> Scenario:
    if not isinstance(payload, dict):
        raise ValueError("each scenario must be a mapping")
    scenario_id = payload.get("id")
    if not isinstance(scenario_id, str) or not scenario_id.strip():
        raise ValueError("each scenario must define a non-empty string `id`")
    if scenario_id == "initial":
        raise ValueError("`initial` is reserved as the implicit default scenario id")
    raw_steps = payload.get("steps", [])
    if not isinstance(raw_steps, list):
        raise ValueError(f"scenario `{scenario_id}` must define `steps` as a list")
    return Scenario(
        scenario_id=scenario_id,
        description=payload.get("description"),
        steps=tuple(parse_scenario_step(item, scenario_id=scenario_id) for item in raw_steps),
    )


def parse_rule(
    payload: dict[str, Any],
    *,
    available_scenarios: set[str] | None = None,
    ruleset_version: int = 1,
) -> Rule:
    if not isinstance(payload, dict):
        raise ValueError("each rule must be a mapping")
    rule_id = payload.get("id")
    if not isinstance(rule_id, str) or not rule_id.strip():
        raise ValueError("each rule must define a non-empty string `id`")
    raw_query = payload.get("query")
    raw_expect = payload.get("expect")
    if raw_query is None:
        raise ValueError(f"rule `{rule_id}` is missing `query`")
    if not isinstance(raw_expect, list) or not raw_expect:
        raise ValueError(f"rule `{rule_id}` must define a non-empty `expect` list")
    scenario = payload.get("scenario", "initial")
    if not isinstance(scenario, str) or not scenario.strip():
        raise ValueError(f"rule `{rule_id}` must define `scenario` as a non-empty string when present")
    if available_scenarios is not None and scenario not in available_scenarios:
        raise ValueError(f"rule `{rule_id}` references unknown scenario `{scenario}`")

    description = payload.get("description")
    if ruleset_version >= 3 and (not isinstance(description, str) or not description.strip()):
        raise ValueError(f"rule `{rule_id}` must define a non-empty string `description` in version 3 rulesets")

    expectations = tuple(parse_expectation(item) for item in raw_expect)
    evaluation_modes = {
        "live" if expectation.kind in LIVE_EXPECTATION_KINDS else "snapshot"
        for expectation in expectations
    }
    if len(evaluation_modes) > 1:
        raise ValueError(
            f"rule `{rule_id}` mixes live and snapshot expectations; split it into separate rules"
        )
    evaluation_mode = next(iter(evaluation_modes)) if evaluation_modes else "snapshot"

    return Rule(
        rule_id=rule_id,
        query=parse_query(raw_query),
        expectations=expectations,
        description=description,
        component=parse_query(payload["component"]) if "component" in payload else None,
        optional=bool(payload.get("optional", False)),
        scenario=scenario,
        evaluation_mode=evaluation_mode,
    )


def parse_contract_import(payload: Any) -> ContractImport:
    if isinstance(payload, str):
        path = payload
    elif isinstance(payload, dict):
        path = payload.get("path")
    else:
        path = None
    if not isinstance(path, str) or not path.strip():
        raise ValueError("contract imports must be strings or mappings with non-empty `path`")
    return ContractImport(path=path)


def parse_contract_host(payload: Any) -> ContractHost:
    if isinstance(payload, str):
        value = payload.strip()
        if not value:
            raise ValueError("contract host entries must be non-empty strings")
        host_id = Path(value).stem or "host"
        if "://" in value:
            return ContractHost(host_id=host_id, url=value)
        return ContractHost(host_id=host_id, path=value)
    if not isinstance(payload, dict):
        raise ValueError("contract hosts must be strings or mappings")
    host_id = payload.get("id")
    raw_url = payload.get("url")
    raw_path = payload.get("path")
    if not isinstance(host_id, str) or not host_id.strip():
        raise ValueError("contract host mappings require non-empty string `id`")
    if bool(raw_url) == bool(raw_path):
        raise ValueError("contract host mappings must define exactly one of `url` or `path`")
    if raw_url is not None and (not isinstance(raw_url, str) or not raw_url.strip()):
        raise ValueError("contract host `url` must be a non-empty string")
    if raw_path is not None and (not isinstance(raw_path, str) or not raw_path.strip()):
        raise ValueError("contract host `path` must be a non-empty string")
    return ContractHost(host_id=host_id.strip(), url=raw_url, path=raw_path)


def parse_query(payload: Any) -> Query:
    if isinstance(payload, str):
        return CssQuery(selector=payload)
    if not isinstance(payload, dict):
        raise ValueError("query must be a string or mapping")

    if "css" in payload:
        selector = payload["css"]
        if not isinstance(selector, str) or not selector.strip():
            raise ValueError("`css` query must be a non-empty string")
        return CssQuery(
            selector=selector,
            pierce_shadow=bool(payload.get("pierce_shadow", False)),
        )

    if "role" in payload:
        role = payload["role"]
        if not isinstance(role, str) or not role.strip():
            raise ValueError("`role` query must be a non-empty string")
        name_match = payload.get("name_match", "exact")
        if name_match not in {"exact", "contains"}:
            raise ValueError("role query `name_match` must be `exact` or `contains`")
        return RoleQuery(
            role=role,
            name=payload.get("name"),
            name_match=name_match,
        )

    if "text" in payload:
        text = payload["text"]
        if not isinstance(text, str) or not text.strip():
            raise ValueError("`text` query must be a non-empty string")
        match = payload.get("match", "contains")
        if match not in {"exact", "contains"}:
            raise ValueError("text query `match` must be `exact` or `contains`")
        return TextQuery(text=text, match=match)

    if "within" in payload:
        raw_within = payload["within"]
        if not isinstance(raw_within, dict):
            raise ValueError("`within` query must be a mapping")
        raw_scope = raw_within.get("scope")
        raw_query = raw_within.get("query")
        if raw_scope is None or raw_query is None:
            raise ValueError("`within` query requires `scope` and `query`")
        return WithinQuery(scope=parse_query(raw_scope), query=parse_query(raw_query))

    if "all" in payload:
        items = payload["all"]
        if not isinstance(items, list) or not items:
            raise ValueError("`all` query must be a non-empty list")
        return AllQuery(tuple(parse_query(item) for item in items))

    if "any" in payload:
        items = payload["any"]
        if not isinstance(items, list) or not items:
            raise ValueError("`any` query must be a non-empty list")
        return AnyQuery(tuple(parse_query(item) for item in items))

    if "not" in payload:
        return NotQuery(parse_query(payload["not"]))

    raise ValueError(f"unsupported query shape: {payload!r}")


def parse_expectation(payload: Any) -> Expectation:
    if isinstance(payload, str):
        return _parse_expectation_mapping({"kind": payload})
    if not isinstance(payload, dict):
        raise ValueError("expectation must be a string or mapping")
    return _parse_expectation_mapping(payload)


def parse_scenario_step(payload: Any, *, scenario_id: str) -> ScenarioStep:
    if not isinstance(payload, dict):
        raise ValueError(f"scenario `{scenario_id}` steps must be mappings")
    kind = payload.get("kind")
    if not isinstance(kind, str) or not kind.strip():
        raise ValueError(f"scenario `{scenario_id}` step is missing a non-empty `kind`")
    normalized = kind.strip().lower()
    if normalized not in SCENARIO_STEP_KINDS:
        raise ValueError(f"scenario `{scenario_id}` step kind `{kind}` is not supported")

    query = parse_query(payload["query"]) if "query" in payload else None
    timeout_ms = int(payload["timeout_ms"]) if "timeout_ms" in payload else None

    if normalized in {"click", "select", "type", "scroll-into-view"} and query is None:
        raise ValueError(f"scenario `{scenario_id}` step `{normalized}` requires `query`")
    if normalized == "type":
        text = payload.get("text")
        if not isinstance(text, str):
            raise ValueError(f"scenario `{scenario_id}` type step requires string `text`")
    else:
        text = None
    if normalized == "select":
        value = payload.get("value")
        if not isinstance(value, str):
            raise ValueError(f"scenario `{scenario_id}` select step requires string `value`")
    else:
        value = None
    if normalized == "press":
        key = payload.get("key")
        if not isinstance(key, str) or not key.strip():
            raise ValueError(f"scenario `{scenario_id}` press step requires string `key`")
    else:
        key = None
    state = payload.get("state")
    if normalized == "wait-for":
        has_query_state = query is not None and state in {"visible", "hidden"}
        has_timeout = timeout_ms is not None
        if not has_query_state and not has_timeout:
            raise ValueError(
                f"scenario `{scenario_id}` wait-for step requires either `timeout_ms` or `query` + `state`"
            )
        if state is not None and state not in {"visible", "hidden"}:
            raise ValueError(
                f"scenario `{scenario_id}` wait-for step `state` must be `visible` or `hidden`"
            )
    elif state is not None:
        raise ValueError(f"scenario `{scenario_id}` step `{normalized}` does not support `state`")

    return ScenarioStep(
        kind=normalized,
        query=query,
        text=text,
        value=value,
        key=key,
        timeout_ms=timeout_ms,
        state=state,
        clear=bool(payload.get("clear", True)),
    )


def _parse_expectation_mapping(payload: dict[str, Any]) -> Expectation:
    kind = payload.get("kind")
    if not isinstance(kind, str) or not kind.strip():
        raise ValueError("expectation must define a non-empty string `kind`")
    normalized = kind.strip().lower()
    normalized = LEGACY_EXPECTATION_ALIASES.get(normalized, normalized)
    if normalized not in SUPPORTED_EXPECTATION_KINDS:
        raise ValueError(f"unsupported expectation kind `{kind}`")

    against = parse_query(payload["against"]) if "against" in payload else None
    width = float(payload["width"]) if "width" in payload else None
    height = float(payload["height"]) if "height" in payload else None
    threshold = float(payload["threshold"]) if "threshold" in payload else None
    path = payload.get("path")
    name = payload.get("name")
    value = payload.get("value")
    equals = int(payload["equals"]) if "equals" in payload else None
    at_least = int(payload["at_least"]) if "at_least" in payload else None
    at_most = int(payload["at_most"]) if "at_most" in payload else None
    if normalized == "min-size" and (width is None or height is None):
        raise ValueError("`min-size` expectation requires both `width` and `height`")
    if normalized == "attr-equals":
        if not isinstance(name, str) or not name.strip():
            raise ValueError("`attr-equals` expectation requires string `name`")
        if not isinstance(value, str):
            raise ValueError("`attr-equals` expectation requires string `value`")
    if normalized in {"text-contains", "value-equals"} and not isinstance(value, str):
        raise ValueError(f"`{normalized}` expectation requires string `value`")
    if normalized == "app-state-equals":
        if not isinstance(path, str) or not path.strip():
            raise ValueError("`app-state-equals` expectation requires non-empty string `path`")
        if "value" not in payload:
            raise ValueError("`app-state-equals` expectation requires `value`")
    if normalized == "count":
        provided = [item is not None for item in (equals, at_least, at_most)]
        if not any(provided):
            raise ValueError("`count` expectation requires at least one of `equals`, `at_least`, or `at_most`")
        if equals is not None and (at_least is not None or at_most is not None):
            raise ValueError("`count` expectation cannot combine `equals` with `at_least` or `at_most`")
    if normalized == "image-scale-at-most" and threshold is None:
        raise ValueError("`image-scale-at-most` expectation requires numeric `threshold`")
    return Expectation(
        kind=normalized,
        against=against,
        full=bool(payload.get("full", False)),
        path=path,
        width=width,
        height=height,
        threshold=threshold,
        name=name,
        value=value,
        equals=equals,
        at_least=at_least,
        at_most=at_most,
    )


def query_to_dict(query: Query) -> dict[str, Any]:
    if isinstance(query, CssQuery):
        payload: dict[str, Any] = {"css": query.selector}
        if query.pierce_shadow:
            payload["pierce_shadow"] = True
        return payload
    if isinstance(query, RoleQuery):
        payload = {"role": query.role}
        if query.name is not None:
            payload["name"] = query.name
        if query.name_match != "exact":
            payload["name_match"] = query.name_match
        return payload
    if isinstance(query, TextQuery):
        payload = {"text": query.text}
        if query.match != "contains":
            payload["match"] = query.match
        return payload
    if isinstance(query, WithinQuery):
        return {
            "within": {
                "scope": query_to_dict(query.scope),
                "query": query_to_dict(query.query),
            }
        }
    if isinstance(query, AllQuery):
        return {"all": [query_to_dict(item) for item in query.queries]}
    if isinstance(query, AnyQuery):
        return {"any": [query_to_dict(item) for item in query.queries]}
    if isinstance(query, NotQuery):
        return {"not": query_to_dict(query.query)}
    raise ValueError(f"unsupported query type: {type(query)!r}")


def expectation_to_dict(expectation: Expectation) -> dict[str, Any]:
    payload: dict[str, Any] = {"kind": expectation.kind}
    if expectation.against is not None:
        payload["against"] = query_to_dict(expectation.against)
    if expectation.full:
        payload["full"] = True
    if expectation.path is not None:
        payload["path"] = expectation.path
    if expectation.width is not None:
        payload["width"] = expectation.width
    if expectation.height is not None:
        payload["height"] = expectation.height
    if expectation.threshold is not None:
        payload["threshold"] = expectation.threshold
    if expectation.name is not None:
        payload["name"] = expectation.name
    if expectation.value is not None:
        payload["value"] = expectation.value
    if expectation.equals is not None:
        payload["equals"] = expectation.equals
    if expectation.at_least is not None:
        payload["at_least"] = expectation.at_least
    if expectation.at_most is not None:
        payload["at_most"] = expectation.at_most
    return payload


def scenario_step_to_dict(step: ScenarioStep) -> dict[str, Any]:
    payload: dict[str, Any] = {"kind": step.kind}
    if step.query is not None:
        payload["query"] = query_to_dict(step.query)
    if step.text is not None:
        payload["text"] = step.text
    if step.value is not None:
        payload["value"] = step.value
    if step.key is not None:
        payload["key"] = step.key
    if step.timeout_ms is not None:
        payload["timeout_ms"] = step.timeout_ms
    if step.state is not None:
        payload["state"] = step.state
    if step.kind == "type" and step.clear is not True:
        payload["clear"] = step.clear
    return payload


def ruleset_to_payload(ruleset: Ruleset) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "version": ruleset.version,
        "rules": [rule_to_payload(rule) for rule in ruleset.rules],
    }
    scenarios = [scenario for scenario in ruleset.scenarios if scenario.scenario_id != "initial"]
    if scenarios:
        payload["scenarios"] = [
            {
                "id": scenario.scenario_id,
                **({"description": scenario.description} if scenario.description else {}),
                "steps": [scenario_step_to_dict(step) for step in scenario.steps],
            }
            for scenario in scenarios
        ]
    if ruleset.imports:
        payload["imports"] = [item.path for item in ruleset.imports]
    return payload


def contract_to_payload(contract: ComponentContract) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "version": contract.version,
        "component_id": contract.component_id,
        "root": query_to_dict(contract.root),
        "rules": [rule_to_payload(rule, include_contract_metadata=False) for rule in contract.rules],
    }
    if contract.description:
        payload["description"] = contract.description
    scenarios = [scenario for scenario in contract.scenarios if scenario.scenario_id != "initial"]
    if scenarios:
        payload["scenarios"] = [
            {
                "id": scenario.scenario_id,
                **({"description": scenario.description} if scenario.description else {}),
                "steps": [scenario_step_to_dict(step) for step in scenario.steps],
            }
            for scenario in scenarios
        ]
    if contract.hosts:
        payload["hosts"] = [
            {
                "id": host.host_id,
                **({"url": host.url} if host.url is not None else {"path": host.path}),
            }
            for host in contract.hosts
        ]
    return payload


def rule_to_payload(rule: Rule, *, include_contract_metadata: bool = True) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "id": rule.rule_id,
        "query": query_to_dict(rule.query),
        "expect": [expectation_to_dict(item) for item in rule.expectations],
    }
    if rule.description:
        payload["description"] = rule.description
    if rule.component is not None:
        payload["component"] = query_to_dict(rule.component)
    if rule.optional:
        payload["optional"] = True
    if rule.scenario != "initial":
        payload["scenario"] = rule.scenario
    if include_contract_metadata:
        if rule.component_id is not None:
            payload["component_id"] = rule.component_id
        if rule.contract_path is not None:
            payload["contract_path"] = rule.contract_path
        if rule.host_id is not None:
            payload["host_id"] = rule.host_id
    return payload


def resolve_contract_host(contract: ComponentContract, host: ContractHost) -> str:
    if host.url is not None:
        return host.url
    if host.path is None:
        raise ValueError(f"contract host `{host.host_id}` is missing both `url` and `path`")
    base = Path(contract.source_path).parent if contract.source_path is not None else Path.cwd()
    return (base / host.path).resolve().as_uri()


def expand_contract_rules(
    contract: ComponentContract,
    *,
    scenario_prefix: str | None = None,
    host_id: str | None = None,
) -> tuple[tuple[Scenario, ...], tuple[Rule, ...]]:
    scenario_map: dict[str, str] = {"initial": "initial"}
    expanded_scenarios: list[Scenario] = []
    for scenario in contract.scenarios:
        if scenario.scenario_id == "initial":
            continue
        expanded_id = (
            scenario.scenario_id
            if scenario_prefix is None
            else f"{scenario_prefix}::{scenario.scenario_id}"
        )
        scenario_map[scenario.scenario_id] = expanded_id
        expanded_scenarios.append(
            Scenario(
                scenario_id=expanded_id,
                steps=scenario.steps,
                description=scenario.description,
            )
        )

    expanded_rules: list[Rule] = []
    for rule in contract.rules:
        scoped_component = (
            contract.root
            if rule.component is None
            else WithinQuery(scope=contract.root, query=rule.component)
        )
        expanded_rules.append(
            Rule(
                rule_id=rule.rule_id,
                query=rule.query,
                expectations=rule.expectations,
                description=rule.description,
                component=scoped_component,
                optional=rule.optional,
                scenario=scenario_map.get(rule.scenario, rule.scenario),
                evaluation_mode=rule.evaluation_mode,
                origin="contract",
                component_id=contract.component_id,
                contract_path=contract.source_path,
                host_id=host_id,
                root_query=contract.root,
            )
        )
    return tuple(expanded_scenarios), tuple(expanded_rules)


def _resolve_ruleset_imports(
    ruleset: Ruleset,
    *,
    source_path: Path,
    seen: set[Path] | None = None,
) -> Ruleset:
    seen = set() if seen is None else set(seen)
    if source_path in seen:
        raise ValueError(f"ruleset import cycle detected at `{source_path}`")
    seen.add(source_path)

    scenarios = list(ruleset.scenarios)
    rules = list(ruleset.rules)
    for index, contract_import in enumerate(ruleset.imports, start=1):
        contract_path = (source_path.parent / contract_import.path).resolve()
        contract = load_component_contract(contract_path)
        prefix = f"{contract.component_id}-{index}"
        imported_scenarios, imported_rules = expand_contract_rules(contract, scenario_prefix=prefix)
        existing_ids = {scenario.scenario_id for scenario in scenarios}
        for scenario in imported_scenarios:
            if scenario.scenario_id not in existing_ids:
                scenarios.append(scenario)
                existing_ids.add(scenario.scenario_id)
        rules.extend(imported_rules)

    return Ruleset(
        version=ruleset.version,
        rules=tuple(rules),
        scenarios=tuple(scenarios),
        imports=ruleset.imports,
        source_path=str(source_path),
    )
