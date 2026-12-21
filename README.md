# ASCII Christmas · V0.5 · three screens

One Christmas tree, drawn in code on three screens. Switch between them with the bar at the bottom (or keys `1` `2` `3`):

- **Morse**: a telegraph message on a phosphor tube. The tree is made of the dots and dashes of "MERRY CHRISTMAS AND A HAPPY NEW YEAR", streaming through the branches; the star blinks S. Ornaments are written in 1s and 0s.
- **Pixel**: an early 16-colour desktop, every pixel computed: menu bar, pinstriped window, dithered night sky and a rotating pixel tree with a garland. Ornaments are 16-colour pixel sprites.
- **ASCII**: the 2026 full-colour character tree. Ornaments are mosaics of coloured characters.

Tap the tree to hang a random ornament (14 kinds with colour variants: star, gift, snowman, gingerbread man, stocking, Santa, sleigh, candy cane, candy, snowflake, Santa hat, bauble, bell, twinkles). The same ornaments follow you across all three screens, each redrawn in that screen's medium. Drag to spin, Share to send a link that carries your ornaments and the screen you are on. *Silent Night* (public domain) is synthesised live: 8-bit on Morse, retro synth on Pixel, music box and bells on ASCII.

**Live:** https://tz-streampower.github.io/Christmas-Tree-Coding/

- Tap or press any key to power on (browsers need a gesture before audio can play). `M` toggles sound, `L` hangs an ornament.
- Everything is procedurally generated in one `index.html` (Canvas 2D + Web Audio): no images, fonts, audio files or dependencies. To run locally, open `index.html` in a browser.
- Earlier versions, including the 1984 → 2026 timeline versions (V0.2, V0.3, the 12-14 interactive build and V0.4), and the London 3D history are listed in [archive/](archive/README.md).
