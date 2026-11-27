"""CLI: python -m ember_checker <base-url> [--name NAME] [--out DIR]
       python -m ember_checker --fixture DIR --name NAME [--out DIR]
"""
from __future__ import annotations

import argparse
import sys

from .fetcher import FixtureFetcher, HttpFetcher, ToolSurfaces
from .runner import run_tool


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="ember_checker")
    ap.add_argument("base_url", nargs="?", help="tool base URL, e.g. https://example.dev")
    ap.add_argument("--fixture", help="offline fixture directory instead of HTTP")
    ap.add_argument("--name", default=None)
    ap.add_argument("--out", default="runs")
    ap.add_argument("--registry", help="registry listing JSON URL")
    ap.add_argument("--docs", help="docs page URL")
    ap.add_argument("--readme", help="README/changelog URL")
    ap.add_argument("--tools-list", help="live tools-list JSON URL")
    args = ap.parse_args(argv)

    extra = {}
    if args.registry:
        extra["registry"] = args.registry
    if args.docs:
        extra["docs"] = args.docs
    if args.readme:
        extra["readme"] = args.readme
    if args.tools_list:
        extra["tools_list"] = args.tools_list

    if args.fixture:
        import os
        base = "https://fixture.invalid"
        # FixtureFetcher resolves by basename; default fixture surfaces
        # mirror the conventional file names in tests/fixtures/*.
        extra.setdefault("docs", base + "/docs.html")
        extra.setdefault("registry", base + "/registry.json")
        extra.setdefault("registry_text", base + "/registry.json")
        extra.setdefault("readme", base + "/readme.md")
        extra.setdefault("tools_list", base + "/tools.json")
        tool = ToolSurfaces.from_base(args.name or os.path.basename(args.fixture.rstrip("/")), base, **extra)
        fetcher = FixtureFetcher(args.fixture)
    else:
        if not args.base_url:
            ap.error("base_url is required unless --fixture is given")
        tool = ToolSurfaces.from_base(args.name or args.base_url, args.base_url, **extra)
        fetcher = HttpFetcher(cache_dir=".cache")

    report = run_tool(tool, fetcher, args.out)
    print(report.render())
    return 0


if __name__ == "__main__":
    sys.exit(main())
