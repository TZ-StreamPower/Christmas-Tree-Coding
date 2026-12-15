# Christmas on Regent Street

Open london/index.html in a WebGL2-capable browser. It loads Three.js r160 from jsDelivr. The separate London-Christmas.html build embeds Three.js and its MIT license for offline viewing.

Drag to orbit, pinch or scroll to zoom, tap to place up to 32 temporary lights. Reset restores the camera. The three buttons select night, sunset and daylight. Reduced motion freezes the snowfall and twinkling. This independent scene does not change the ASCII page or its sharing flow.

The street is a stylised original interpretation of the West End. The overhead lights take inspiration from [Regent Street's festive spirits](https://www.regentstreetonline.com/news/festive-spirits-return-for-2026). All geometry and textures are generated locally.

## Export

Install Playwright and Chromium in a development environment, then run `node export.cjs` from london/. The static GLB uses shared mesh data. In Blender import via glTF 2.0. The sky, lighting presets, animated snow, painted contact shadows, canvas signs and glows are browser effects and are excluded. Use the HTML for the animated experience.

## Collaboration

Codex maintains the page and exporter. Antigravity may work on issue #4 in london/addons/windows.js and isolated tests on antigravity/london-windows. Keep main and the mobile QA worktree untouched.
