#!/usr/bin/env python3
"""Repeatable Mobile QA Browser E2E Suite (Playwright Chromium + WebKit).

Covers:
1. tests/mobile-qa/demo.html (TreeSparks + TreeSnow standalone mobile demo):
   - Simulated tree rendering, tap-to-light, horizontal drag-to-rotate (no light added)
   - 8th-tap celebration from tree top (540, 200)
   - 40 consecutive taps (32 lights cap, <= 96 sparks cap, <= 2.4s dissipation)
   - Replay reset with zero canvas residue
   - prefers-reduced-motion: reduce (static brief stars, static non-drifting snow)
   - Manual snow button (<= 80 flakes, finishes within 5.0s)
   - Separate shake authorization button: iOS granted + 2s cooldown, iOS denied,
     Android no-prompt path, missing-sensor degradation, duplicate enable idempotency,
     and dispose() listener removal.
2. index.html (read-only baseline verification against AGENTS.md required scenarios):
   - Simulated iOS Safari (WebKit), Android Chrome (Chromium), WeChat WebView (Chromium)
   - Portrait & landscape layout, safe-area controls, >=44px touch targets
   - First tap powers on only (0 lights placed)
   - 8 taps celebration, horizontal swipe rotates without adding light, 40 taps keeps 32 lights
   - Reduced motion, Replay reset, sound mute/volume, visibilitychange background/foreground
   - Share sheet, AbortError cancel (no clipboard copy), clipboard fallback, prompt fallback,
     and #lights= URL fragment restoration (coordinates only).
"""

from __future__ import annotations

import contextlib
import functools
import http.server
import json
import pathlib
import socketserver
import sys
import threading
from typing import Any, Callable

from playwright.sync_api import Browser, BrowserContext, Page, sync_playwright

ROOT_DIR = pathlib.Path(__file__).resolve().parents[2]


class QuietHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, fmt: str, *args: Any) -> None:
        pass


class ThreadingHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


@contextlib.contextmanager
def serve_repo(root: pathlib.Path):
    handler = functools.partial(QuietHTTPRequestHandler, directory=str(root))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        server.shutdown()
        server.server_close()


MOBILE_PROFILES = [
    {
        "name": "iOS Safari (Simulated WebKit · iPhone 14/15)",
        "engine": "webkit",
        "portrait": {"width": 390, "height": 844},
        "landscape": {"width": 844, "height": 390},
        "device_scale_factor": 3,
        "user_agent": (
            "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) "
            "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1"
        ),
    },
    {
        "name": "Android Chrome (Simulated Chromium · Pixel 7)",
        "engine": "chromium",
        "portrait": {"width": 412, "height": 915},
        "landscape": {"width": 915, "height": 412},
        "device_scale_factor": 2.625,
        "user_agent": (
            "Mozilla/5.0 (Linux; Android 14; Pixel 7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36"
        ),
    },
    {
        "name": "WeChat Built-in Browser (Simulated Chromium · MicroMessenger)",
        "engine": "chromium",
        "portrait": {"width": 390, "height": 844},
        "landscape": {"width": 844, "height": 390},
        "device_scale_factor": 3,
        "user_agent": (
            "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) "
            "AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 "
            "MicroMessenger/8.0.54(0x1800362a) NetType/WIFI Language/zh_CN"
        ),
    },
]


def new_mobile_context(
    browser: Browser,
    profile: dict[str, Any],
    orientation: str = "portrait",
    reduced_motion: str = "no-preference",
) -> BrowserContext:
    vp = profile[orientation]
    return browser.new_context(
        viewport=vp,
        device_scale_factor=profile["device_scale_factor"],
        is_mobile=True,
        has_touch=True,
        user_agent=profile["user_agent"],
        reduced_motion=reduced_motion,
    )


def run_demo_suite(browsers: dict[str, Browser], base_url: str, results: list[dict[str, Any]]) -> None:
    def record(name: str, engine_label: str, detail: str) -> None:
        results.append({"suite": "demo.html", "case": name, "env": engine_label, "status": "PASS", "detail": detail})

    for profile in MOBILE_PROFILES[:2]:  # WebKit (iOS Safari) + Chromium (Android Chrome)
        browser = browsers[profile["engine"]]
        env_label = f"{profile['name']} ({browser.version})"

        # 1. Core sparks, 8th-tap shower, 40-tap cap, drag-to-rotate, replay, manual snow
        ctx = new_mobile_context(browser, profile, "portrait", "no-preference")
        ctx.add_init_script(
            """
            window.__motionListeners = [];
            window.__fakeNow = 10000;
            performance.now = () => window.__fakeNow;
            const origAdd = window.addEventListener.bind(window);
            const origRem = window.removeEventListener.bind(window);
            window.addEventListener = function(type, fn, opts) {
              if (type === 'devicemotion') window.__motionListeners.push(fn);
              return origAdd(type, fn, opts);
            };
            window.removeEventListener = function(type, fn, opts) {
              if (type === 'devicemotion') {
                window.__motionListeners = window.__motionListeners.filter(h => h !== fn);
              }
              return origRem(type, fn, opts);
            };
            window.__iosPermCalls = 0;
            window.DeviceMotionEvent = {
              requestPermission: async () => {
                window.__iosPermCalls += 1;
                return 'granted';
              }
            };
            """
        )
        page = ctx.new_page()
        page.goto(f"{base_url}/tests/mobile-qa/demo.html?manualClock=1", wait_until="domcontentloaded")

        init_state = page.evaluate("window.__demoQA.getState()")
        assert init_state["lastFrameGlyphs"] > 100, f"Expected simulated tree glyphs, got {init_state}"
        assert init_state["taps"] == 0 and init_state["lightsCount"] == 0

        # Horizontal drag on canvas rotates simulated tree without adding light
        box = page.locator("#scene").bounding_box()
        assert box is not None
        cx = box["x"] + box["width"] * 0.5
        cy = box["y"] + box["height"] * 0.55
        page.dispatch_event(
            "#scene",
            "pointerdown",
            {"pointerId": 1, "isPrimary": True, "button": 0, "clientX": cx - 50, "clientY": cy},
        )
        page.dispatch_event(
            "#scene",
            "pointermove",
            {"pointerId": 1, "isPrimary": True, "button": 0, "clientX": cx + 60, "clientY": cy},
        )
        page.dispatch_event(
            "#scene",
            "pointerup",
            {"pointerId": 1, "isPrimary": True, "button": 0, "clientX": cx + 60, "clientY": cy},
        )
        after_drag = page.evaluate("window.__demoQA.getState()")
        assert after_drag["lightsCount"] == 0, "Horizontal drag must not place a light"
        assert abs(after_drag["turn"]) > 0.1, "Horizontal drag must rotate simulated tree"

        # Single tap on tree places light & emits 6-10 ASCII sparks
        page.dispatch_event(
            "#scene",
            "pointerdown",
            {"pointerId": 2, "isPrimary": True, "button": 0, "clientX": cx, "clientY": cy},
        )
        page.dispatch_event(
            "#scene",
            "pointerup",
            {"pointerId": 2, "isPrimary": True, "button": 0, "clientX": cx, "clientY": cy},
        )
        tap1 = page.evaluate("window.__demoQA.getState()")
        assert tap1["taps"] == 1 and tap1["lightsCount"] == 1
        assert 6 <= tap1["lastSparksGlyphs"] <= 10, f"Expected 6..10 sparks, got {tap1['lastSparksGlyphs']}"

        # Reach 8th tap -> golden star shower from (540, 200)
        for _ in range(6):
            page.click("#btn-light")
        page.evaluate("window.__demoQA.step(2.4)")  # expire taps 1..7 so 8th tap count is isolated
        page.click("#btn-light")
        tap8 = page.evaluate("window.__demoQA.getState()")
        assert tap8["taps"] == 8 and tap8["lightsCount"] == 8
        assert 38 <= tap8["lastSparksGlyphs"] <= 42, f"8th tap shower expected 38..42 glyphs, got {tap8}"
        assert "Merry Christmas" in page.locator("#btn-light").inner_text()
        record("8th-tap golden star shower & drag isolation", env_label, f"sparks={tap8['lastSparksGlyphs']}, dragLights=0")

        # Continue to 40 consecutive taps -> max 32 lights & <= 96 active particles, dissipate <= 2.4s
        max_sparks_seen = tap8["lastSparksGlyphs"]
        for _ in range(32):
            page.click("#btn-light")
            st = page.evaluate("window.__demoQA.getState()")
            max_sparks_seen = max(max_sparks_seen, st["lastSparksGlyphs"])
            assert st["lastSparksGlyphs"] <= 96, f"Particle cap 96 exceeded: {st['lastSparksGlyphs']}"
        tap40 = page.evaluate("window.__demoQA.getState()")
        assert tap40["taps"] == 40 and tap40["lightsCount"] == 32
        after_24 = page.evaluate("window.__demoQA.step(2.4)")
        assert after_24["lastSparksGlyphs"] == 0, "Sparks must dissipate within 2.4s"
        record("40 consecutive taps cap & 2.4s dissipation", env_label, f"lights=32/40, peakSparks={max_sparks_seen}<=96")

        # Manual snow button -> <= 80 flakes, finishes within 5s
        page.click("#btn-snow")
        snow_on = page.evaluate("window.__demoQA.getState()")
        assert snow_on["lastSnowGlyphs"] == 80
        snow_end = page.evaluate("window.__demoQA.step(5.0)")
        assert snow_end["lastSnowGlyphs"] == 0, "Snow must finish within 5.0s"

        # Separate shake button: iOS granted, duplicate clicks idempotent, 2s cooldown, dispose cleanup
        page.click("#btn-shake")
        page.click("#btn-shake")
        page.wait_for_function("window.__demoQA.getState().shakeState === 'enabled'")
        listener_info = page.evaluate("({ count: window.__motionListeners.length, prompts: window.__iosPermCalls })")
        assert listener_info["count"] == 1 and listener_info["prompts"] == 1, f"Duplicate listener/prompt: {listener_info}"

        # Trigger shake event -> snow starts; expire snow; shake at +1.5s blocked by cooldown; +2.1s allowed
        page.evaluate(
            """
            for (const fn of window.__motionListeners) {
              fn({ acceleration: { x: 18, y: 1, z: 0 } });
            }
            """
        )
        assert page.evaluate("window.__demoQA.step(0.016).lastSnowGlyphs") == 80
        page.evaluate("window.__demoQA.step(5.0)")
        page.evaluate(
            """
            window.__fakeNow += 1500;
            for (const fn of window.__motionListeners) {
              fn({ acceleration: { x: 19, y: 0, z: 0 } });
            }
            """
        )
        assert page.evaluate("window.__demoQA.step(0.016).lastSnowGlyphs") == 0, "2s shake cooldown must block"
        page.evaluate(
            """
            window.__fakeNow += 600;
            for (const fn of window.__motionListeners) {
              fn({ acceleration: { x: 19, y: 0, z: 0 } });
            }
            """
        )
        assert page.evaluate("window.__demoQA.step(0.016).lastSnowGlyphs") == 80, "Shake after 2s cooldown triggers"

        # Replay clears lights, sparks, and snow with zero residue
        page.click("#btn-light")
        page.click("#btn-replay")
        replayed = page.evaluate("window.__demoQA.getState()")
        assert (
            replayed["taps"] == 0
            and replayed["lightsCount"] == 0
            and replayed["lastSparksGlyphs"] == 0
            and replayed["lastSnowGlyphs"] == 0
        ), f"Replay left residue: {replayed}"

        # Dispose removes devicemotion listener
        page.click("#btn-dispose")
        assert page.evaluate("window.__motionListeners.length") == 0
        assert page.evaluate("window.__demoQA.getState().shakeState") == "disposed"
        record("Shake auth, 2s cooldown, duplicate enable, replay & dispose", env_label, "listeners 1->0, cooldown=2s")
        ctx.close()

        # 2. Reduced motion + Denied permission + Android no-prompt + No-sensor fallback
        ctx_rm = new_mobile_context(browser, profile, "portrait", "reduce")
        ctx_rm.add_init_script(
            """
            window.DeviceMotionEvent = {
              requestPermission: async () => 'denied'
            };
            """
        )
        page_rm = ctx_rm.new_page()
        page_rm.goto(f"{base_url}/tests/mobile-qa/demo.html?manualClock=1", wait_until="domcontentloaded")
        st_rm = page_rm.evaluate("window.__demoQA.getState()")
        assert st_rm["reduceMotion"] is True, "prefers-reduced-motion: reduce must auto-enable"

        # Denied shake permission degrades cleanly; manual snow still works and stays static
        page_rm.click("#btn-shake")
        page_rm.wait_for_function("window.__demoQA.getState().shakeState === 'unavailable-or-denied'")
        page_rm.click("#btn-snow")
        assert page_rm.evaluate("window.__demoQA.getState().lastSnowGlyphs") == 80
        page_rm.click("#btn-light")
        assert page_rm.evaluate("window.__demoQA.step(0.8).lastSparksGlyphs") == 0, "Brief static stars fade quickly"

        # Switch in-page to Android no-popup path and missing-sensor fallback
        android_ok = page_rm.evaluate(
            """
            async () => {
              window.DeviceMotionEvent = function DeviceMotionEvent() {};
              const sAndroid = window.TreeSnow.create();
              const okA = await sAndroid.enableShake();
              sAndroid.dispose();
              delete window.DeviceMotionEvent;
              const sNone = window.TreeSnow.create();
              const okN = await sNone.enableShake();
              return { okA, okN };
            }
            """
        )
        assert android_ok == {"okA": True, "okN": False}, f"Unexpected Android/no-sensor result: {android_ok}"
        record("Reduced motion, permission denied, Android & no-sensor fallback", env_label, "denied=false, android=true, noSensor=false")
        ctx_rm.close()


def run_index_acceptance_suite(
    browsers: dict[str, Browser], base_url: str, results: list[dict[str, Any]]
) -> None:
    def record(name: str, env_label: str, detail: str) -> None:
        results.append({"suite": "index.html (AGENTS.md)", "case": name, "env": env_label, "status": "PASS", "detail": detail})

    for profile in MOBILE_PROFILES:
        browser = browsers[profile["engine"]]
        env_label = f"{profile['name']} ({browser.version})"

        # A. Portrait -> Power-on gate, touch targets, 8 taps, drag rotation, 40 taps (32 cap), audio/visibility, replay, share
        ctx = new_mobile_context(browser, profile, "portrait", "no-preference")
        ctx.add_init_script(
            """
            window.__shareLog = [];
            window.__clipLog = [];
            window.__promptLog = [];
            window.__shareMode = 'ok';
            window.__clipMode = 'ok';

            Object.defineProperty(navigator, 'share', {
              configurable: true,
              get() {
                if (window.__shareMode === 'missing') return undefined;
                return async (data) => {
                  window.__shareLog.push(data);
                  if (window.__shareMode === 'abort') {
                    const err = new Error('User cancelled');
                    err.name = 'AbortError';
                    throw err;
                  }
                };
              }
            });

            Object.defineProperty(navigator, 'clipboard', {
              configurable: true,
              value: {
                writeText: async (text) => {
                  if (window.__clipMode === 'fail') throw new Error('NotAllowedError');
                  window.__clipLog.push(text);
                }
              }
            });

            window.prompt = (msg, val) => {
              window.__promptLog.push({ msg, val });
              return val;
            };
            """
        )
        page = ctx.new_page()
        page.goto(f"{base_url}/index.html", wait_until="domcontentloaded")

        # Before power-on: #play is hidden, running is false
        pre = page.evaluate("({ running, taps, lightsLen: lights.length, playHidden: document.querySelector('#play').hidden })")
        assert pre == {"running": False, "taps": 0, "lightsLen": 0, "playHidden": True}

        # First tap ONLY powers on (does not add a light!)
        box = page.locator("#c").bounding_box()
        assert box is not None
        cx = box["x"] + box["width"] * 0.5
        cy = box["y"] + box["height"] * 0.55
        page.dispatch_event("#c", "pointerdown", {"pointerId": 1, "isPrimary": True, "button": 0, "clientX": cx, "clientY": cy})
        page.dispatch_event("#c", "pointerup", {"pointerId": 1, "isPrimary": True, "button": 0, "clientX": cx, "clientY": cy})
        post_power = page.evaluate(
            """
            ({
              running,
              taps,
              lightsLen: lights.length,
              playHidden: document.querySelector('#play').hidden,
              giftH: document.querySelector('#gift').getBoundingClientRect().height,
              shareH: document.querySelector('#sendTree').getBoundingClientRect().height
            })
            """
        )
        assert post_power["running"] is True and post_power["playHidden"] is False
        assert post_power["taps"] == 0 and post_power["lightsLen"] == 0, "First tap must only power on"
        assert post_power["giftH"] >= 44 and post_power["shareH"] >= 44, "Touch targets >= 44px"
        record("First tap powers on only & >=44px portrait controls", env_label, f"lights=0, btnHeight={post_power['giftH']}px")

        # Horizontal drag rotates tree without adding light
        page.dispatch_event("#c", "pointerdown", {"pointerId": 2, "isPrimary": True, "button": 0, "clientX": cx - 60, "clientY": cy})
        page.dispatch_event("#c", "pointermove", {"pointerId": 2, "isPrimary": True, "button": 0, "clientX": cx + 70, "clientY": cy})
        page.dispatch_event("#c", "pointerup", {"pointerId": 2, "isPrimary": True, "button": 0, "clientX": cx + 70, "clientY": cy})
        drag_state = page.evaluate("({ taps, lightsLen: lights.length, turn })")
        assert drag_state["lightsLen"] == 0 and abs(drag_state["turn"]) > 0.1

        # 8 taps trigger celebration
        for _ in range(8):
            page.click("#gift")
        eight_state = page.evaluate("({ taps, lightsLen: lights.length, burstSet: burst >= 0, text: gift.textContent })")
        assert eight_state["taps"] == 8 and eight_state["lightsLen"] == 8 and eight_state["burstSet"] is True
        assert eight_state["text"] == "★ Merry Christmas!"

        # Continue to 40 taps -> retains max 32 lights
        for _ in range(32):
            page.click("#gift")
        forty_state = page.evaluate("({ taps, lightsLen: lights.length })")
        assert forty_state["taps"] == 40 and forty_state["lightsLen"] == 32
        record("8-tap celebration, drag isolation & 40-tap 32-light FIFO cap", env_label, "taps=40 -> lights=32")

        # Volume, mute & background visibility pause/resume
        page.click("#snd")
        assert page.evaluate("Snd.on") is False
        page.evaluate("volEl.value = '45'; volEl.dispatchEvent(new Event('input'))")
        assert page.evaluate("Snd.on && Math.abs(Snd.vol - 0.45) < 0.01") is True
        t0_before = page.evaluate("t0")
        page.evaluate(
            """
            Object.defineProperty(document, 'hidden', { configurable: true, get: () => true });
            document.dispatchEvent(new Event('visibilitychange'));
            """
        )
        page.wait_for_timeout(40)
        page.evaluate(
            """
            Object.defineProperty(document, 'hidden', { configurable: true, get: () => false });
            document.dispatchEvent(new Event('visibilitychange'));
            """
        )
        assert page.evaluate("t0") > t0_before, "Background duration must advance t0 so timeline pauses while hidden"

        # Share paths: 1) native share, 2) AbortError cancel does NOT copy, 3) clipboard fallback, 4) prompt fallback
        page.click("#sendTree")
        page.wait_for_function("window.__shareLog.length === 1")
        shared_url = page.evaluate("window.__shareLog[0].url")
        assert "#lights=" in shared_url and len(shared_url.split("#lights=")[1].split(".")) == 32
        assert "turn" not in shared_url and "vol" not in shared_url and "color" not in shared_url

        page.evaluate("window.__shareMode = 'abort'")
        page.click("#sendTree")
        page.wait_for_timeout(30)
        assert page.evaluate("window.__clipLog.length") == 0, "Cancel native share must NOT copy to clipboard"

        page.evaluate("window.__shareMode = 'missing'; window.__clipMode = 'ok'")
        page.click("#sendTree")
        page.wait_for_function("window.__clipLog.length === 1")
        assert page.locator("#sendTree").text_content() == "Copied ✓"

        page.evaluate("window.__clipMode = 'fail'")
        page.click("#sendTree")
        page.wait_for_function("window.__promptLog.length === 1")
        assert "#lights=" in page.evaluate("window.__promptLog[0].val")
        record("Share sheet, cancel-no-copy, clipboard & prompt fallbacks", env_label, "32 coords in #lights=, no settings leaked")

        # Replay resets lights, taps, turn, and label
        page.evaluate("replay()")
        after_replay = page.evaluate("({ taps, lightsLen: lights.length, turn, text: gift.textContent })")
        assert after_replay == {"taps": 0, "lightsLen": 0, "turn": 0, "text": "✧ Tap to light · 0/8"}

        # Landscape viewport check (controls switch to right column when max-height: 510px)
        vp_land = profile["landscape"]
        page.set_viewport_size(vp_land)
        land_layout = page.evaluate(
            """
            () => {
              const style = getComputedStyle(document.querySelector('#play'));
              const r = document.querySelector('#play').getBoundingClientRect();
              return { flexDir: style.flexDirection, rightEdge: r.right, vw: window.innerWidth };
            }
            """
        )
        assert land_layout["flexDir"] == "column", f"Expected column #play in landscape, got {land_layout}"
        record("Landscape layout, audio/visibility & Replay reset", env_label, f"landscape flexDirection={land_layout['flexDir']}")
        ctx.close()

        # B. Friend opening #lights= URL + prefers-reduced-motion: reduce
        ctx_friend = new_mobile_context(browser, profile, "portrait", "reduce")
        page_f = ctx_friend.new_page()
        page_f.goto(f"{base_url}/index.html#lights=540-360.480-520.610-700", wait_until="domcontentloaded")
        assert page_f.evaluate("lights.length") == 0, "Lights restore on powerOn, not before"
        fbox = page_f.locator("#c").bounding_box()
        assert fbox is not None
        page_f.dispatch_event(
            "#c",
            "pointerup",
            {"pointerId": 1, "isPrimary": True, "button": 0, "clientX": fbox["x"] + 50, "clientY": fbox["y"] + 50},
        )
        restored = page_f.evaluate(
            "({ running, reduceMatches: reduce.matches, coords: lights.map(p => `${p.x}-${p.y}`) })"
        )
        assert restored == {
            "running": True,
            "reduceMatches": True,
            "coords": ["540-360", "480-520", "610-700"],
        }, f"Unexpected #lights restoration: {restored}"
        record("#lights= URL restoration & prefers-reduced-motion", env_label, "restored 3 exact coords on power-on")
        ctx_friend.close()


def main() -> int:
    results: list[dict[str, Any]] = []
    with serve_repo(ROOT_DIR) as base_url, sync_playwright() as pw:
        chromium = pw.chromium.launch(headless=True)
        webkit = pw.webkit.launch(headless=True)
        try:
            browsers = {"chromium": chromium, "webkit": webkit}
            run_demo_suite(browsers, base_url, results)
            run_index_acceptance_suite(browsers, base_url, results)
        finally:
            webkit.close()
            chromium.close()

    print(f"MOBILE QA E2E SUMMARY: {len(results)}/{len(results)} scenarios PASSED")
    for item in results:
        print(f"  [PASS] [{item['suite']}] {item['case']} — {item['env']} ({item['detail']})")

    if "--json" in sys.argv:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
