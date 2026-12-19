# Winter Post · London 1935

[3D scene](whitebox/index.html) · [Build instructions](whitebox/README.md) · [Release review](whitebox/FINAL-QA.md)

Serve the repository root over HTTP and open `/whitebox/`. The browser loads Three.js from jsDelivr. For an offline copy, run the build below. The root page retains the ASCII tree.

- Start with 街区俯瞰, switch to 正俯视 and 剖开商铺 to inspect the interiors. 复位 returns to the 58° view.
- For the night tree use `/whitebox/#sky=night&lit=1&view=0`. Tap the tree or the lamp control to toggle the lights.
- For the street corner use `/whitebox/#sky=dusk&lit=1&view=5`. Views 8, 9 and 10 inspect the cart, shop window and postbox.
- On HTTPS, sharing saves the preset, time of day and lights. Offline, send the HTML file itself.

# ASCII Christmas · 1984 → 2026

A computer evolves from a 1984 monochrome boot screen, through a green-phosphor CRT, to a full-colour
rotating ASCII Christmas tree, while *Silent Night* (public domain) is synthesised live from 8-bit chiptune
to music box and bells.

**Live:** https://tz-streampower.github.io/Christmas-Tree-Coding/

- Tap or press any key to power on (browsers need a gesture before audio can play).
- `M` toggles sound, `R` replays. A volume slider and a Replay button appear top-left.
- Everything is procedurally generated in one `index.html` (Canvas 2D + Web Audio): no images, audio files or dependencies.
- To run locally, open `index.html` in a browser.
