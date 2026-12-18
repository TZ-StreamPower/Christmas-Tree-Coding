#!/usr/bin/env python3
"""Render and measure LondonKerbside (A4) inside the real London scene.

The server rewrites london/index.html on the fly: Three.js r160 comes from a
local copy and LondonKerbside is added to the addon list, the same one-line
change Codex would make when integrating. The file on disk is not touched.

Writes london/reports/claude/*.png and prints JSON metrics.
Needs Python Playwright and a Chromium (set CHROME to its path if Playwright's
own browser is not installed) plus three@0.160.0 (THREE_MIN_JS or /tmp/three-r160).
"""
from __future__ import annotations

import contextlib, functools, http.server, json, os, pathlib, socketserver, threading
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[3]
OUT = ROOT / "london" / "reports" / "claude"
THREE = pathlib.Path(os.environ.get("THREE_MIN_JS", "/tmp/three-r160/node_modules/three/build/three.min.js"))
CDN = "https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.min.js"


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path.startswith("/__three.min.js"):
            body, kind = THREE.read_bytes(), "text/javascript"
        elif self.path.split("?")[0] == "/london/index.html":
            html = (ROOT / "london" / "index.html").read_text(encoding="utf-8")
            html = html.replace(CDN, "/__three.min.js")
            html = html.replace('<script src="addons/street.js"></script>',
                                '<script src="addons/street.js"></script>\n<script src="addons/kerbside.js"></script>')
            old = "const addons=[LondonWindows.create(T),LondonStreet.create(T)];"
            assert old in html, "addon list changed upstream; update this harness"
            html = html.replace(old, "const addons=[LondonWindows.create(T),LondonStreet.create(T),LondonKerbside.create(T)];")
            body, kind = html.encode(), "text/html; charset=utf-8"
        else:
            return super().do_GET()
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


@contextlib.contextmanager
def serve():
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(Handler, directory=str(ROOT)))
    httpd.daemon_threads = True
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{httpd.server_address[1]}"
    finally:
        httpd.shutdown()


# Close-up cameras: (position, target)
SHOTS = {
    "barrow": ([-0.4, 1.7, -12.2], [-2.6, 1.0, -14.6]),
    "pillar-bench": ([0.3, 1.5, 13.4], [1.6, 0.6, 9.6]),
}

FREEZE = """([p,t])=>{camera=function(){C.fov=42;C.updateProjectionMatrix();C.position.set(...p);C.lookAt(...t);sky.position.copy(C.position)}}"""

MEASURE = """()=>{
  const g=addons.find(a=>a.name==='LondonKerbside');
  const s=new THREE.Scene();s.add(g);g.updateMatrixWorld(true);
  R.info.autoReset=false;R.info.reset();R.render(s,C);
  const r={drawCalls:R.info.render.calls,triangles:R.info.render.triangles,budget:g.userData.budget};
  R.info.autoReset=true;S.add(g);
  const before={geometries:R.info.memory.geometries,textures:R.info.memory.textures};
  S.remove(g);g.dispose();g.dispose();R.render(S,C);
  r.memoryBefore=before;r.memoryAfter={geometries:R.info.memory.geometries,textures:R.info.memory.textures};
  r.childrenAfterDispose=g.children.length;return r}"""


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    launch = {"args": ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]}
    if os.environ.get("CHROME"):
        launch["executable_path"] = os.environ["CHROME"]
    results = {}
    with serve() as base, sync_playwright() as pw:
        browser = pw.chromium.launch(**launch)
        page = browser.new_page(viewport={"width": 900, "height": 600})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(base + "/london/index.html")
        page.wait_for_function("typeof addons!=='undefined' && addons.length===3", timeout=60000)
        page.wait_for_timeout(1500)
        for i, mode in enumerate(["night", "sunset", "daylight"]):
            page.evaluate(f"light({i})")
            for name, cam in SHOTS.items():
                page.evaluate(FREEZE, cam)
                page.wait_for_timeout(700)
                page.screenshot(path=str(OUT / f"{name}-{mode}.png"))
        page.evaluate("light(0)")
        page.evaluate("camera=function(){C.fov=50;C.updateProjectionMatrix();C.position.set(9,9,24);C.lookAt(0,1,-2);sky.position.copy(C.position)}")
        page.wait_for_timeout(700)
        page.screenshot(path=str(OUT / "overview-night.png"))
        results["measure"] = page.evaluate(MEASURE)
        mobile = browser.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=1, has_touch=True)
        mobile.on("pageerror", lambda e: errors.append(str(e)))
        mobile.goto(base + "/london/index.html")
        mobile.wait_for_function("typeof addons!=='undefined' && addons.length===3", timeout=60000)
        mobile.wait_for_timeout(1500)
        mobile.screenshot(path=str(OUT / "wide-390x844-night.png"))
        results["pageErrors"] = errors
        browser.close()
    print(json.dumps(results, indent=1))
    m = results["measure"]
    assert not errors, errors
    assert m["drawCalls"] <= 10 and m["triangles"] <= 8000, m
    assert m["memoryAfter"]["geometries"] < m["memoryBefore"]["geometries"], m


if __name__ == "__main__":
    main()
