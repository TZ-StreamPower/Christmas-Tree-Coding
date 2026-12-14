/* ------------------------------------------------------------------ *
 *  TreeSparks — ASCII chain sparks & 8th-tap golden star shower.
 *  Plain browser script, zero dependencies, caller-driven draw loop.
 *  Scene space: 1080x1320 (DPR and viewport offset handled by caller).
 * ------------------------------------------------------------------ */
(function (global) {
  'use strict';

  var SCENE_W = 1080;
  var SCENE_H = 1320;
  var TREE_TOP_X = 540;
  var TREE_TOP_Y = 200;
  var MAX_PARTICLES = 96;
  var MAX_LIFETIME = 2.4;

  var FONT_STACK = '"DejaVu Sans Mono","Menlo","Consolas","Courier New",monospace';
  var TAP_GLYPHS = ['*', '+', '.', 'o', 'x', '^'];
  var SHOWER_GLYPHS = ['*', '+', '.', '^'];
  var TAP_COLORS = ['#ffdb85', '#8effcf', '#ff827b', '#9dcfff', '#ffc2ea', '#ffe9a8'];
  var GOLD_COLORS = ['#ffd76a', '#ffe699', '#fff4cc', '#ffbf3f'];

  function clamp(v, min, max) {
    return v < min ? min : v > max ? max : v;
  }

  function create(options) {
    var opts = options || {};
    var rand = typeof opts.random === 'function' ? opts.random : Math.random;
    var particles = [];
    var emitCalls = 0;

    function randRange(min, max) {
      return min + rand() * (max - min);
    }

    function pick(list) {
      return list[Math.floor(rand() * list.length) % list.length];
    }

    function pushParticles(batch) {
      for (var i = 0; i < batch.length; i++) {
        particles.push(batch[i]);
      }
      if (particles.length > MAX_PARTICLES) {
        particles.splice(0, particles.length - MAX_PARTICLES);
      }
    }

    function spawnTapSparks(originX, originY) {
      var sparkCount = 6 + Math.floor(rand() * 5); // 6..10 ASCII sparks per tap
      var batch = [];
      var baseAngle = randRange(0, Math.PI * 2);

      for (var i = 0; i < sparkCount; i++) {
        var angle = baseAngle + (i / sparkCount) * Math.PI * 2 + randRange(-0.28, 0.28);
        var speed = randRange(105, 255);
        var staticR = randRange(10, 28);
        batch.push({
          kind: 'tap',
          glyph: pick(TAP_GLYPHS),
          color: pick(TAP_COLORS),
          originX: originX,
          originY: originY,
          vx: Math.cos(angle) * speed,
          vy: Math.sin(angle) * speed - randRange(25, 65),
          gravity: 285,
          drag: 2.2,
          staticX: clamp(originX + Math.cos(angle) * staticR, 12, SCENE_W - 12),
          staticY: clamp(originY + Math.sin(angle) * staticR, 12, SCENE_H - 12),
          size: Math.round(randRange(22, 34)),
          age: 0,
          ttl: randRange(0.75, 1.22),
          reduceTtl: randRange(0.32, 0.48),
          reduceKeep: true,
          phase: randRange(0, Math.PI * 2),
          twinkle: randRange(7, 13)
        });
      }
      return batch;
    }

    function spawnGoldenShower() {
      var showerCount = 32;
      var batch = [];

      for (var i = 0; i < showerCount; i++) {
        // Fan upward and outward from tree top (540, 200), then cascade down
        var spread = (i / (showerCount - 1)) * 2 - 1; // -1..1
        var angle = -Math.PI / 2 + spread * 1.18 + randRange(-0.12, 0.12);
        var speed = randRange(150, 360);
        var staticAngle = (i / showerCount) * Math.PI * 2;
        var staticR = 18 + (i % 4) * 15;
        batch.push({
          kind: 'shower',
          glyph: SHOWER_GLYPHS[i % SHOWER_GLYPHS.length],
          color: GOLD_COLORS[i % GOLD_COLORS.length],
          originX: TREE_TOP_X,
          originY: TREE_TOP_Y,
          vx: Math.cos(angle) * speed,
          vy: Math.sin(angle) * speed - randRange(20, 75),
          gravity: 470,
          drag: 0.85,
          staticX: TREE_TOP_X + Math.cos(staticAngle) * staticR,
          staticY: TREE_TOP_Y + Math.sin(staticAngle) * staticR * 0.72,
          size: Math.round(randRange(26, 40)),
          age: 0,
          ttl: Math.min(MAX_LIFETIME - 0.04, randRange(1.62, 2.34)),
          reduceTtl: randRange(0.45, 0.65),
          reduceKeep: i % 3 === 0,
          phase: randRange(0, Math.PI * 2),
          twinkle: randRange(8, 15)
        });
      }
      return batch;
    }

    function emit(payload) {
      var info = payload || {};
      var px = typeof info.x === 'number' && Number.isFinite(info.x) ? info.x : TREE_TOP_X;
      var py = typeof info.y === 'number' && Number.isFinite(info.y) ? info.y : 625;

      px = clamp(px, 0, SCENE_W);
      py = clamp(py, 0, SCENE_H);

      emitCalls += 1;
      var tapIndex =
        typeof info.count === 'number' && Number.isFinite(info.count) && info.count >= 1
          ? Math.floor(info.count)
          : emitCalls;
      emitCalls = tapIndex;

      var batch = spawnTapSparks(px, py);
      if (tapIndex > 0 && tapIndex % 8 === 0) {
        var shower = spawnGoldenShower();
        for (var i = 0; i < shower.length; i++) {
          batch.push(shower[i]);
        }
      }

      pushParticles(batch);
    }

    function draw(ctx, dt, reduceMotion) {
      var stepDt = typeof dt === 'number' && Number.isFinite(dt) && dt > 0 ? dt : 0;
      var reduced = Boolean(reduceMotion);

      if (particles.length === 0) {
        return;
      }

      // Advance ages and prune expired particles (strictly <= 2.4s)
      var writeIdx = 0;
      for (var i = 0; i < particles.length; i++) {
        var p = particles[i];
        p.age += stepDt;
        var limit = reduced ? Math.min(p.ttl, p.reduceTtl) : Math.min(p.ttl, MAX_LIFETIME);
        if (p.age < limit) {
          particles[writeIdx++] = p;
        }
      }
      particles.length = writeIdx;

      if (!ctx || particles.length === 0) {
        return;
      }

      ctx.save();
      try {
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.globalCompositeOperation = 'source-over';

        for (var j = 0; j < particles.length; j++) {
          var item = particles[j];
          if (reduced && !item.reduceKeep) {
            continue;
          }

          var lifeLimit = reduced ? Math.min(item.ttl, item.reduceTtl) : Math.min(item.ttl, MAX_LIFETIME);
          var progress = clamp(item.age / lifeLimit, 0, 1);
          var fade = 1 - progress * progress;

          var drawX;
          var drawY;
          var alpha;

          if (reduced) {
            drawX = item.staticX;
            drawY = item.staticY;
            alpha = fade * 0.92;
            ctx.shadowBlur = 0;
          } else {
            var damp = (1 - Math.exp(-item.drag * item.age)) / item.drag;
            var shimmer = 0.78 + 0.22 * Math.sin(item.age * item.twinkle + item.phase);
            drawX = item.originX + item.vx * damp;
            if (item.kind === 'shower') {
              drawX += Math.sin(item.age * 4.2 + item.phase) * 7;
            }
            drawY = item.originY + item.vy * damp + 0.5 * item.gravity * item.age * item.age;
            alpha = clamp(fade * shimmer, 0, 1);
            ctx.shadowColor = item.color;
            ctx.shadowBlur = item.kind === 'shower' ? 12 : 8;
          }

          if (alpha <= 0.01 || drawX < -60 || drawX > SCENE_W + 60 || drawY < -120 || drawY > SCENE_H + 80) {
            continue;
          }

          ctx.globalAlpha = alpha;
          ctx.fillStyle = item.color;
          ctx.font = item.size + 'px ' + FONT_STACK;
          ctx.fillText(item.glyph, drawX, drawY);
        }
      } finally {
        ctx.restore();
      }
    }

    function reset() {
      particles.length = 0;
      emitCalls = 0;
    }

    return {
      emit: emit,
      draw: draw,
      reset: reset
    };
  }

  global.TreeSparks = {
    create: create
  };
})(typeof window !== 'undefined' ? window : globalThis);
