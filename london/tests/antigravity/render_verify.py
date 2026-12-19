#!/usr/bin/env python3
"""Repeatable WebGL verification & visual capture for London 3D A1 & A2 addons.

Captures (into london/reports/antigravity/):
  - closeup-night.png        (900x600, Christmas Snow Night — shop window showcase)
  - closeup-sunset.png       (900x600, Sunset Glow — shop window showcase)
  - closeup-daylight.png     (900x600, Winter Daylight — shop window showcase)
  - street-closeup-night.png (900x600, Night — cast-iron bollard, wet drain grate & curb snow)
  - wide-390x844-night.png   (390x844 mobile portrait — wide street view)

Measures via WebGL renderer.info (main camera, excluding static shadow pre-pass):
  - LondonWindows actual draw calls (<= 12) & triangles (<= 10,000)
  - LondonStreet actual draw calls (<= 8) & triangles (<= 6,000)
  - dispose() GPU geometry & texture release verification (zero residue, idempotent)
"""

from __future__ import annotations

import contextlib
import http.server
import json
import os
import pathlib
import socketserver
import threading
from typing import Any

from playwright.sync_api import sync_playwright

ROOT_DIR = pathlib.Path(__file__).resolve().parents[3]
REPORT_DIR = ROOT_DIR / "london" / "reports" / "antigravity"


def find_three_min_js() -> pathlib.Path:
    candidates = [
        pathlib.Path(os.environ["THREE_MIN_JS"]) if os.environ.get("THREE_MIN_JS") else None,
        pathlib.Path("/tmp/three-r160/node_modules/three/build/three.min.js"),
        ROOT_DIR / "node_modules" / "three" / "build" / "three.min.js",
    ]
    for p in candidates:
        if p and p.is_file():
            return p
    raise FileNotFoundError(
        "Three.js r160 three.min.js not found. Set THREE_MIN_JS or install three@0.160.0 in /tmp/three-r160."
    )


class ThreadingHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


@contextlib.contextmanager
def serve_offline(root: pathlib.Path, three_path: pathlib.Path):
    three_bytes = three_path.read_bytes()

    class OfflineHandler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            super().__init__(*args, directory=str(root), **kwargs)

        def do_GET(self) -> None:
            if self.path.split("?", 1)[0] == "/vendor/three.min.js":
                self.send_response(200)
                self.send_header("Content-Type", "application/javascript; charset=utf-8")
                self.send_header("Content-Length", str(len(three_bytes)))
                self.end_headers()
                self.wfile.write(three_bytes)
                return
            super().do_GET()

        def log_message(self, fmt: str, *args: Any) -> None:
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), OfflineHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        server.shutdown()
        server.server_close()


def main() -> int:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    three_path = find_three_min_js()

    with serve_offline(ROOT_DIR, three_path) as base_url, sync_playwright() as pw:
        browser = pw.chromium.launch(
            headless=True,
            args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"],
        )
        try:
            browser_version = browser.version
            console_errors: list[str] = []

            # 1. Desktop 900x600 WebGL measurement + 3 lighting period close-ups + street close-up
            ctx = browser.new_context(viewport={"width": 900, "height": 600}, device_scale_factor=1)
            page = ctx.new_page()
            page.on("pageerror", lambda err: console_errors.append(str(err)))
            page.on(
                "console",
                lambda msg: console_errors.append(msg.text) if msg.type == "error" else None,
            )

            url = f"{base_url}/london/tests/antigravity/harness.html?three=/vendor/three.min.js&hud=0"
            page.goto(url, wait_until="domcontentloaded")
            page.wait_for_function("window.__londonQA && window.__londonQA.ready === true", timeout=15000)

            win_metrics = page.evaluate("window.__londonQA.measureOnly('windows')")
            str_metrics = page.evaluate("window.__londonQA.measureOnly('street')")
            both_metrics = page.evaluate("window.__londonQA.measureOnly('both')")

            assert 0 < win_metrics["calls"] <= 12, f"Windows draw calls exceeded 12: {win_metrics}"
            assert 0 < win_metrics["triangles"] <= 10000, f"Windows triangles exceeded 10000: {win_metrics}"
            assert 0 < str_metrics["calls"] <= 8, f"Street draw calls exceeded 8: {str_metrics}"
            assert 0 < str_metrics["triangles"] <= 6000, f"Street triangles exceeded 6000: {str_metrics}"

            # Three lighting periods close-up (window showcase: toy train, gifts, mini fir)
            for mode_idx, filename in [
                (0, "closeup-night.png"),
                (1, "closeup-sunset.png"),
                (2, "closeup-daylight.png"),
            ]:
                page.evaluate(f"window.__londonQA.setMode({mode_idx}); window.__londonQA.setCameraPreset('window_closeup');")
                page.screenshot(path=str(REPORT_DIR / filename))

            # Street curb close-up (Night: cast-iron bollard, brass wear collar, wet drain grate & curb snow)
            page.evaluate("window.__londonQA.setMode(0); window.__londonQA.setCameraPreset('street_closeup');")
            page.screenshot(path=str(REPORT_DIR / "street-closeup-night.png"))

            # Verify own-resource GPU disposal
            dispose_report = page.evaluate("window.__londonQA.testDispose()")
            assert dispose_report["after"]["windowsChildren"] == 0
            assert dispose_report["after"]["streetChildren"] == 0
            assert dispose_report["freedGeometries"] >= 10, f"Expected geometries freed: {dispose_report}"
            assert dispose_report["freedTextures"] == 6, f"Expected 6 procedural textures freed: {dispose_report}"
            ctx.close()

            # 2. Mobile 390x844 portrait wide view (simulated iPhone viewport)
            ctx_mob = browser.new_context(
                viewport={"width": 390, "height": 844},
                device_scale_factor=2,
                is_mobile=True,
                has_touch=True,
            )
            page_mob = ctx_mob.new_page()
            page_mob.on("pageerror", lambda err: console_errors.append(str(err)))
            page_mob.goto(url, wait_until="domcontentloaded")
            page_mob.wait_for_function("window.__londonQA && window.__londonQA.ready === true", timeout=15000)
            page_mob.evaluate("window.__londonQA.setMode(0); window.__londonQA.setCameraPreset('wide_street');")
            page_mob.screenshot(path=str(REPORT_DIR / "wide-390x844-night.png"))
            ctx_mob.close()

            assert not console_errors, f"Console/page errors detected: {console_errors}"

            summary = {
                "browser": f"Chromium {browser_version} (SwiftShader WebGL2)",
                "windows": win_metrics,
                "street": str_metrics,
                "combined": both_metrics,
                "dispose": dispose_report,
                "screenshots": [
                    "closeup-night.png",
                    "closeup-sunset.png",
                    "closeup-daylight.png",
                    "street-closeup-night.png",
                    "wide-390x844-night.png",
                ],
            }
            print(json.dumps(summary, indent=2))
            return 0
        finally:
            browser.close()


if __name__ == "__main__":
    raise SystemExit(main())
