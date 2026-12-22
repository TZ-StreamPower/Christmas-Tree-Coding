# ASCII Christmas · V0.5 · three screens

One Christmas tree, drawn in code on three screens. Switch between them with the bar at the bottom (or keys `1` `2` `3`):

- **Morse**: a telegraph message on a phosphor tube. The tree is made of the dots and dashes of "MERRY CHRISTMAS AND A HAPPY NEW YEAR", streaming through the branches; the star blinks S. Ornaments are written in 1s and 0s; behind the tree the city, the fireworks and Santa's sleigh are keyed in 1s, 0s, dots and dashes too.
- **Pixel**: an early 16-colour desktop seen through an old tube (muted colour, colour bleed, aperture grille, rounded glass), every pixel computed: menu bar, pinstriped window, dithered night sky and a rotating pixel tree with a garland. Ornaments are 16-colour pixel sprites. Original little game characters in Santa hats (a robot, a slime, a cat, a penguin) stroll across the desktop, each with its own chiptune sound, and a pixel sleigh crosses the sky.
- **ASCII**: the 2026 full-colour character tree. Ornaments are the real ornaments wearing a translucent skin of streaming code, which now and then glitches into pure code. Behind it is London on Christmas night: Big Ben, the Eye and the skyline in silhouette, a cheering crowd in the street, fireworks with a soft crackle and distant cheers, and Santa's sleigh crossing the moon through the clouds.

Tap the tree to hang a random ornament (14 kinds with colour variants: star, gift, snowman, gingerbread man, stocking, Santa, sleigh, candy cane, candy, snowflake, Santa hat, bauble, bell, twinkles). The same ornaments follow you across all three screens, each redrawn in that screen's medium. Drag to spin, Share to send a link that carries your ornaments and the screen you are on. *Silent Night* (public domain) is synthesised live: 8-bit on Morse, retro synth on Pixel, music box and bells on ASCII.

**Live:** https://tz-streampower.github.io/Christmas-Tree-Coding/

- **Share** opens a poster of your tree (1080×1350, with a QR code that opens it) to save or send to WeChat Moments, Xiaohongshu or Instagram, plus the link itself. The address bar always carries your ornaments and screen, so sharing from a browser's own menu (WeChat's ··· included) sends your decorated tree; link cards use `share-card.jpg` and `share-square.jpg`.
- Tap or press any key to power on (browsers need a gesture before audio can play). `M` toggles sound, `L` hangs an ornament.
- Everything is procedurally generated in one `index.html` (Canvas 2D + Web Audio): no images (apart from the two link-preview pictures), fonts, audio files or dependencies; even the QR code is encoded in the page. To run locally, open `index.html` in a browser.
- Earlier versions, including the 1984 → 2026 timeline versions (V0.2, V0.3, the 12-14 interactive build and V0.4), and the London 3D history are listed in [archive/](archive/README.md).
