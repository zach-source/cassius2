from __future__ import annotations

import argparse
import asyncio

from browser_fixture_utils import capture_fixture
from cassius2.browser.chromium import ChromiumHarness
from raw_fixture_catalog import RAW_FIXTURE_SPECS, raw_fixture_spec
from raw_fixture_utils import write_raw_fixture


async def _generate(names: list[str] | None) -> None:
    specs = [raw_fixture_spec(name) for name in names] if names else list(RAW_FIXTURE_SPECS)
    async with ChromiumHarness() as browser:
        for spec in specs:
            captured = await capture_fixture(
                browser,
                spec.page,
                width=spec.width,
                height=spec.height,
                delay_ms=spec.delay_ms,
            )
            path = write_raw_fixture(
                name=spec.name,
                source_page=spec.page,
                artifacts=captured.artifacts,
            )
            print(f"wrote {path}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate stored raw CDP fixtures from local HTML pages.")
    parser.add_argument("names", nargs="*", help="optional raw fixture names to regenerate")
    args = parser.parse_args()
    asyncio.run(_generate(args.names or None))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
