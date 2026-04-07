from __future__ import annotations

import argparse
import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from mcp.server.fastmcp import Context, FastMCP
from starlette.applications import Starlette
from starlette.responses import JSONResponse
from starlette.routing import Mount, Route
import uvicorn

from .. import service

CHECK_ARTIFACTS = {
    "report.json": "report_path",
    "repair-bundle.json": "bundle_path",
    "repair-prompt.md": "prompt_path",
    "run-manifest.json": "manifest_path",
}
SYNTHESIZE_ARTIFACTS = {
    "report.json": "report_path",
}
COMPARE_ARTIFACTS = {
    "delta.json": "delta_path",
    "delta.md": "delta_md_path",
}
CALIBRATE_ARTIFACTS = {
    "calibration.json": "calibration_path",
    "calibration.md": "calibration_md_path",
    "case-results.json": "case_results_path",
}
PROJECT_RESOURCE_PATHS = {
    "cassius2://project/scoring/scorecard.json": (
        "examples/stress-catalog/scoring/out/scorecard.json",
        "application/json",
    ),
    "cassius2://project/scoring/scorecard.md": (
        "examples/stress-catalog/scoring/out/scorecard.md",
        "text/markdown",
    ),
    "cassius2://project/calibration/calibration.json": (
        "examples/stress-catalog/calibration/out/calibration.json",
        "application/json",
    ),
    "cassius2://project/calibration/calibration.md": (
        "examples/stress-catalog/calibration/out/calibration.md",
        "text/markdown",
    ),
}
RESOURCE_GROUPS = {
    "check": CHECK_ARTIFACTS,
    "synthesize": SYNTHESIZE_ARTIFACTS,
    "compare": COMPARE_ARTIFACTS,
    "calibrate": CALIBRATE_ARTIFACTS,
}


@dataclass(slots=True, frozen=True)
class RunRecord:
    run_id: str
    tool_kind: str
    source: str | None
    session_id: str | None
    created_at: str
    artifacts: dict[str, str] = field(default_factory=dict)


class RunIndex:
    def __init__(self, *, project_root: Path) -> None:
        self.project_root = project_root
        self._runs: dict[str, RunRecord] = {}
        self._latest_global: dict[str, str] = {}
        self._latest_by_session: dict[tuple[str, str], str] = {}

    def register(
        self,
        *,
        tool_kind: str,
        source: str | None,
        session_id: str | None,
        artifacts: dict[str, str],
    ) -> RunRecord:
        record = RunRecord(
            run_id=str(uuid4()),
            tool_kind=tool_kind,
            source=source,
            session_id=session_id,
            created_at=datetime.now(timezone.utc).isoformat(),
            artifacts=artifacts,
        )
        self._runs[record.run_id] = record
        self._latest_global[tool_kind] = record.run_id
        if session_id is not None:
            self._latest_by_session[(session_id, tool_kind)] = record.run_id
        return record

    def get_run_artifact(self, run_id: str, tool_kind: str, artifact_name: str) -> Path:
        record = self._runs.get(run_id)
        if record is None:
            raise ValueError(f"unknown cassius2 run id `{run_id}`")
        if record.tool_kind != tool_kind:
            raise ValueError(
                f"run `{run_id}` belongs to `{record.tool_kind}`, not requested tool `{tool_kind}`"
            )
        artifact_path = record.artifacts.get(artifact_name)
        if artifact_path is None:
            raise ValueError(f"run `{run_id}` does not expose `{artifact_name}`")
        return _require_existing_path(Path(artifact_path), label=artifact_name)

    def get_latest_artifact(
        self,
        *,
        session_id: str | None,
        tool_kind: str,
        artifact_name: str,
    ) -> Path:
        run_id: str | None = None
        if session_id is not None:
            run_id = self._latest_by_session.get((session_id, tool_kind))
        if run_id is None:
            run_id = self._latest_global.get(tool_kind)
        if run_id is None:
            raise ValueError(f"no `{tool_kind}` run has been recorded for latest resource lookup")
        return self.get_run_artifact(run_id, tool_kind, artifact_name)

    def latest_run_id(self, *, session_id: str | None, tool_kind: str) -> str | None:
        if session_id is not None:
            session_run = self._latest_by_session.get((session_id, tool_kind))
            if session_run is not None:
                return session_run
        return self._latest_global.get(tool_kind)


class CassiusMCPServer:
    def __init__(self, *, project_root: Path | None = None) -> None:
        resolved_project_root = project_root or service.find_repo_root(Path.cwd()) or Path.cwd()
        self.project_root = resolved_project_root.resolve()
        self.index = RunIndex(project_root=self.project_root)
        self.mcp = FastMCP("cassius2")
        self._register_tools()
        self._register_resources()

    def build_http_app(self) -> Starlette:
        async def healthz(_request: Any) -> JSONResponse:
            return JSONResponse({"ok": True, "server": "cassius2-mcp"})

        sse_app = self.mcp.sse_app("/messages")
        return Starlette(routes=[Route("/healthz", healthz), Mount("/", app=sse_app)])

    def _register_tools(self) -> None:
        @self.mcp.tool(
            name="capture",
            description="Capture a live page into a normalized cassius2 snapshot.",
        )
        async def capture(
            url: str,
            out: str,
            screenshot_out: str | None = None,
            width: int = 1280,
            height: int = 900,
            wait_until: str = "networkidle",
            delay_ms: int = 250,
            headed: bool = False,
            full_page_screenshot: bool = False,
            ctx: Context | None = None,
        ) -> dict[str, Any]:
            result = await _tool_call(
                lambda: service.run_capture(
                    url=url,
                    out=out,
                    screenshot_out=screenshot_out,
                    width=width,
                    height=height,
                    wait_until=wait_until,
                    delay_ms=delay_ms,
                    headed=headed,
                    full_page_screenshot=full_page_screenshot,
                )
            )
            record = self.index.register(
                tool_kind="capture",
                source=url,
                session_id=_session_id_from_context(ctx),
                artifacts={
                    "snapshot.json": result["snapshot_path"],
                    **(
                        {"screenshot.png": result["screenshot_path"]}
                        if result.get("screenshot_path") is not None
                        else {}
                    ),
                },
            )
            return {
                "run_id": record.run_id,
                "snapshot_path": result["snapshot_path"],
                "screenshot_path": result["screenshot_path"],
                "summary": result["summary"],
            }

        @self.mcp.tool(
            name="inspect",
            description="Inspect a saved snapshot or live page and summarize its rendered structure.",
        )
        async def inspect(
            source: str,
            json_out: str | None = None,
            width: int = 1280,
            height: int = 900,
            wait_until: str = "networkidle",
            delay_ms: int = 250,
            headed: bool = False,
            full_page_screenshot: bool = False,
            ctx: Context | None = None,
        ) -> dict[str, Any]:
            result = await _tool_call(
                lambda: service.run_inspect(
                    source=source,
                    json_out=json_out,
                    width=width,
                    height=height,
                    wait_until=wait_until,
                    delay_ms=delay_ms,
                    headed=headed,
                    full_page_screenshot=full_page_screenshot,
                )
            )
            record = self.index.register(
                tool_kind="inspect",
                source=source,
                session_id=_session_id_from_context(ctx),
                artifacts={"inspect.json": result["json_path"]} if result["json_path"] else {},
            )
            return {
                "run_id": record.run_id,
                "source": source,
                "json_path": result["json_path"],
                "summary": result["summary"],
            }

        @self.mcp.tool(
            name="check",
            description="Run cassius2 verification and write report, repair bundle, prompt, and manifest outputs.",
        )
        async def check(
            out_dir: str,
            url: str | None = None,
            rules: str | None = None,
            scenario: str | None = None,
            replay_manifest: str | None = None,
            design_config: str | None = None,
            width: int = 1280,
            height: int = 900,
            from_width: int | None = None,
            to_width: int | None = None,
            step: int = 16,
            screenshot: bool = False,
            wait_until: str = "networkidle",
            delay_ms: int = 250,
            headed: bool = False,
            full_page_screenshot: bool = False,
            ctx: Context | None = None,
        ) -> dict[str, Any]:
            result = await _tool_call(
                lambda: service.run_check(
                    url=url,
                    rules=rules,
                    scenario=scenario,
                    replay_manifest=replay_manifest,
                    design_config=design_config,
                    out_dir=out_dir,
                    width=width,
                    height=height,
                    from_width=from_width,
                    to_width=to_width,
                    step=step,
                    screenshot=screenshot,
                    wait_until=wait_until,
                    delay_ms=delay_ms,
                    headed=headed,
                    full_page_screenshot=full_page_screenshot,
                )
            )
            record = self.index.register(
                tool_kind="check",
                source=replay_manifest or rules or url,
                session_id=_session_id_from_context(ctx),
                artifacts=_collect_artifacts(result, CHECK_ARTIFACTS),
            )
            summary = result["summary"]
            return {
                "run_id": record.run_id,
                "ok": summary["ok"],
                "out_dir": result["out_dir"],
                "report_path": result["report_path"],
                "bundle_path": result["bundle_path"],
                "prompt_path": result["prompt_path"],
                "run_manifest_path": result["manifest_path"],
                "rule_count": len(summary.get("rules", [])),
                "repair_target_count": len(summary.get("repair_targets", [])),
                "advisory_count": len(summary.get("advisories", [])),
            }

        @self.mcp.tool(
            name="synthesize",
            description="Generate starter rules and component-contract seeds from a rendered page or snapshot.",
        )
        async def synthesize(
            source: str,
            out: str,
            contracts_out: str | None = None,
            report_out: str | None = None,
            design_config: str | None = None,
            width: int = 1280,
            height: int = 900,
            wait_until: str = "networkidle",
            delay_ms: int = 250,
            headed: bool = False,
            full_page_screenshot: bool = False,
            ctx: Context | None = None,
        ) -> dict[str, Any]:
            result = await _tool_call(
                lambda: service.run_synthesize(
                    source=source,
                    out=out,
                    contracts_out=contracts_out,
                    report_out=report_out,
                    design_config=design_config,
                    width=width,
                    height=height,
                    wait_until=wait_until,
                    delay_ms=delay_ms,
                    headed=headed,
                    full_page_screenshot=full_page_screenshot,
                )
            )
            record = self.index.register(
                tool_kind="synthesize",
                source=source,
                session_id=_session_id_from_context(ctx),
                artifacts=_collect_artifacts(result, SYNTHESIZE_ARTIFACTS),
            )
            return {
                "run_id": record.run_id,
                "rules_path": result["rules_path"],
                "contract_paths": result["contract_paths"],
                "contract_count": result["contract_count"],
                "report_path": result["report_path"],
            }

        @self.mcp.tool(
            name="compare",
            description="Compare two cassius2 reports or output directories and write delta outputs.",
        )
        async def compare(
            before: str,
            after: str,
            out: str,
            ctx: Context | None = None,
        ) -> dict[str, Any]:
            result = await _tool_call(lambda: service.run_compare(before=before, after=after, out=out))
            record = self.index.register(
                tool_kind="compare",
                source=f"{before} -> {after}",
                session_id=_session_id_from_context(ctx),
                artifacts=_collect_artifacts(result, COMPARE_ARTIFACTS),
            )
            return {
                "run_id": record.run_id,
                "delta_path": result["delta_path"],
                "delta_md_path": result["delta_md_path"],
                "summary": result["delta"].get("summary", {}),
            }

        @self.mcp.tool(
            name="calibrate",
            description="Run governed calibration cases and measure cassius2 signal precision and recall.",
        )
        async def calibrate(
            manifest: str,
            out: str,
            ctx: Context | None = None,
        ) -> dict[str, Any]:
            result = await _tool_call(lambda: service.run_calibrate(manifest=manifest, out=out))
            record = self.index.register(
                tool_kind="calibrate",
                source=manifest,
                session_id=_session_id_from_context(ctx),
                artifacts=_collect_artifacts(result, CALIBRATE_ARTIFACTS),
            )
            payload = result["payload"]
            return {
                "run_id": record.run_id,
                "calibration_path": result["calibration_path"],
                "calibration_md_path": result["calibration_md_path"],
                "case_results_path": result["case_results_path"],
                "governance": result["governance"],
                "summary": payload.get("summary", {}),
                "surfaces": payload.get("surfaces", {}),
            }

    def _register_resources(self) -> None:
        for tool_kind, artifact_map in RESOURCE_GROUPS.items():
            for artifact_name in artifact_map:
                mime_type = _mime_type_for_artifact(artifact_name)
                run_uri = f"cassius2://runs/{{run_id}}/{tool_kind}/{artifact_name}"
                latest_uri = f"cassius2://latest/{tool_kind}/{artifact_name}"
                self.mcp.resource(run_uri, mime_type=mime_type)(
                    self._make_run_resource(tool_kind=tool_kind, artifact_name=artifact_name)
                )
                self.mcp.resource(latest_uri, mime_type=mime_type)(
                    self._make_latest_resource(tool_kind=tool_kind, artifact_name=artifact_name)
                )

        for uri, (relative_path, mime_type) in PROJECT_RESOURCE_PATHS.items():
            project_path = self.project_root / relative_path
            self.mcp.resource(uri, mime_type=mime_type)(
                self._make_project_resource(project_path)
            )

    def _make_run_resource(self, *, tool_kind: str, artifact_name: str):
        def resource(run_id: str) -> str:
            path = self.index.get_run_artifact(run_id, tool_kind, artifact_name)
            return _read_text_resource(path)

        return resource

    def _make_latest_resource(self, *, tool_kind: str, artifact_name: str):
        def resource() -> str:
            path = self.index.get_latest_artifact(
                session_id=_session_id_from_context(_context_or_none(self.mcp)),
                tool_kind=tool_kind,
                artifact_name=artifact_name,
            )
            return _read_text_resource(path)

        return resource

    def _make_project_resource(self, project_path: Path):
        def resource() -> str:
            return _read_text_resource(
                _require_existing_path(project_path, label=str(project_path))
            )

        return resource


def build_mcp_server(*, project_root: Path | None = None) -> CassiusMCPServer:
    return CassiusMCPServer(project_root=project_root)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="cassius2-mcp")
    subparsers = parser.add_subparsers(dest="command")

    stdio = subparsers.add_parser("stdio", help="run the cassius2 MCP server over stdio")
    stdio.set_defaults(handler=_handle_stdio)

    http = subparsers.add_parser("http", help="run the cassius2 MCP server over local HTTP/SSE")
    http.add_argument("--host", default="127.0.0.1", help="bind host")
    http.add_argument("--port", type=int, default=8765, help="bind port")
    http.set_defaults(handler=_handle_http)

    return parser


async def _handle_stdio(args: argparse.Namespace) -> int:
    server = build_mcp_server()
    await server.mcp.run_stdio_async()
    return 0


def _handle_http(args: argparse.Namespace) -> int:
    server = build_mcp_server()
    app = server.build_http_app()
    uvicorn.run(app, host=args.host, port=args.port, log_level="info")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not hasattr(args, "handler"):
        parser.print_help()
        return 2
    handler = args.handler
    if asyncio.iscoroutinefunction(handler):
        return asyncio.run(handler(args))
    return handler(args)


async def _tool_call(factory: Any) -> Any:
    try:
        return await factory()
    except SystemExit as exc:
        raise ValueError(str(exc)) from exc


def _collect_artifacts(result: dict[str, Any], artifact_map: dict[str, str]) -> dict[str, str]:
    artifacts: dict[str, str] = {}
    for artifact_name, result_key in artifact_map.items():
        artifact_path = result.get(result_key)
        if artifact_path:
            artifacts[artifact_name] = str(artifact_path)
    return artifacts


def _session_id_from_context(ctx: Context | None) -> str | None:
    if ctx is None:
        return None
    try:
        client_id = ctx.client_id
    except Exception:
        return None
    if client_id is None:
        return None
    return str(client_id)


def _context_or_none(mcp: FastMCP) -> Context | None:
    try:
        return mcp.get_context()
    except Exception:
        return None


def _read_text_resource(path: Path) -> str:
    return _require_existing_path(path, label=str(path)).read_text()


def _require_existing_path(path: Path, *, label: str) -> Path:
    resolved = path.resolve()
    if not resolved.exists() or not resolved.is_file():
        raise ValueError(f"cassius2 artifact not found: {label}")
    return resolved


def _mime_type_for_artifact(name: str) -> str:
    if name.endswith(".json"):
        return "application/json"
    if name.endswith(".md"):
        return "text/markdown"
    return "text/plain"


if __name__ == "__main__":
    raise SystemExit(main())
