/* ------------------------------------------------------------------ *
 *  TreeSnow — Manual & shake-triggered ASCII snowfall for 1080x1320.
 *  Plain browser script, zero dependencies, caller-driven draw loop.
 *  Sensor readings are processed instantaneously in memory only.
 * ------------------------------------------------------------------ */
(function (global) {
  'use strict';

  var SCENE_W = 1080;
  var SCENE_H = 1320;
  var MAX_FLAKES = 80;
  var MAX_DURATION = 5.0;
  var DEFAULT_COOLDOWN_MS = 2000;
  var DEFAULT_THRESHOLD = 13.5;

  var FONT_STACK = '"DejaVu Sans Mono","Menlo","Consolas","Courier New",monospace';
  var SNOW_GLYPHS = ['*', '.', '+', 'o'];
  var SNOW_COLORS = ['#ffffff', '#e3f3ff', '#cbe6ff', '#fff9eb'];

  function clamp(v, min, max) {
    return v < min ? min : v > max ? max : v;
  }

  function defaultNow() {
    if (typeof performance !== 'undefined' && performance && typeof performance.now === 'function') {
      return performance.now();
    }
    return Date.now();
  }

  function create(options) {
    var opts = options || {};
    var rand = typeof opts.random === 'function' ? opts.random : Math.random;
    var nowFn = typeof opts.now === 'function' ? opts.now : defaultNow;
    var target = opts.target || global;
    var cooldownMs =
      typeof opts.cooldownMs === 'number' && Number.isFinite(opts.cooldownMs) && opts.cooldownMs >= 0
        ? opts.cooldownMs
        : DEFAULT_COOLDOWN_MS;
    var threshold =
      typeof opts.threshold === 'number' && Number.isFinite(opts.threshold) && opts.threshold > 0
        ? opts.threshold
        : DEFAULT_THRESHOLD;

    var flakes = [];
    var sessionRemaining = 0;
    var listening = false;
    var pendingEnable = null;
    var lifecycleToken = 0;

    // Transient scalars only — never persisted, logged, or queued
    var lastShakeMs = -Infinity;
    var hasPrevG = false;
    var prevGx = 0;
    var prevGy = 0;
    var prevGz = 0;

    function randRange(min, max) {
      return min + rand() * (max - min);
    }

    function makeFlake(index, total) {
      var bandX = ((index + rand()) / Math.max(1, total)) * (SCENE_W - 56) + 28;
      return {
        glyph: SNOW_GLYPHS[index % SNOW_GLYPHS.length],
        color: SNOW_COLORS[index % SNOW_COLORS.length],
        x: clamp(bandX + randRange(-26, 26), 24, SCENE_W - 24),
        y: randRange(36, SCENE_H - 90),
        vy: randRange(135, 255),
        swayAmp: randRange(24, 64),
        swayFreq: randRange(1.4, 3.1),
        phase: randRange(0, Math.PI * 2),
        size: Math.round(randRange(20, 34)),
        baseAlpha: randRange(0.68, 0.96),
        age: 0,
        ttl: randRange(3.6, MAX_DURATION - 0.05)
      };
    }

    function trigger() {
      sessionRemaining = MAX_DURATION;

      for (var i = 0; i < flakes.length; i++) {
        flakes[i].age = 0;
        flakes[i].ttl = randRange(3.6, MAX_DURATION - 0.05);
      }

      var needed = MAX_FLAKES - flakes.length;
      for (var j = 0; j < needed; j++) {
        flakes.push(makeFlake(flakes.length, MAX_FLAKES));
      }
      if (flakes.length > MAX_FLAKES) {
        flakes.length = MAX_FLAKES;
      }
    }

    function onDeviceMotion(event) {
      if (!listening || !event) {
        return;
      }

      var acc = event.acceleration;
      var accG = event.accelerationIncludingGravity;

      var hasLin =
        Boolean(acc) &&
        typeof acc.x === 'number' &&
        typeof acc.y === 'number' &&
        typeof acc.z === 'number' &&
        Number.isFinite(acc.x) &&
        Number.isFinite(acc.y) &&
        Number.isFinite(acc.z);

      var hasGrav =
        Boolean(accG) &&
        typeof accG.x === 'number' &&
        typeof accG.y === 'number' &&
        typeof accG.z === 'number' &&
        Number.isFinite(accG.x) &&
        Number.isFinite(accG.y) &&
        Number.isFinite(accG.z);

      if (!hasLin && !hasGrav) {
        return;
      }

      var linMag = hasLin ? Math.hypot(acc.x, acc.y, acc.z) : 0;
      var gravScore = 0;

      if (hasGrav) {
        var gMag = Math.hypot(accG.x, accG.y, accG.z);
        var netFromGravity = Math.abs(gMag - 9.81);
        var deltaG = hasPrevG ? Math.hypot(accG.x - prevGx, accG.y - prevGy, accG.z - prevGz) : 0;
        prevGx = accG.x;
        prevGy = accG.y;
        prevGz = accG.z;
        hasPrevG = true;
        gravScore = Math.max(netFromGravity, deltaG * 0.85);
      }

      var intensity = Math.max(linMag, gravScore);
      if (intensity < threshold) {
        return;
      }

      var currentMs = nowFn();
      if (currentMs - lastShakeMs < cooldownMs) {
        return;
      }

      lastShakeMs = currentMs;
      trigger();
    }

    function attachListener() {
      if (listening || !target || typeof target.addEventListener !== 'function') {
        return;
      }
      target.addEventListener('devicemotion', onDeviceMotion, false);
      listening = true;
    }

    function enableShake() {
      if (listening) {
        return Promise.resolve(true);
      }
      if (pendingEnable) {
        return pendingEnable;
      }
      if (!target || typeof target.addEventListener !== 'function') {
        return Promise.resolve(false);
      }
      if (target.isSecureContext === false) {
        return Promise.resolve(false);
      }

      var DME = target.DeviceMotionEvent;
      if (typeof DME === 'undefined' || DME === null) {
        return Promise.resolve(false);
      }

      var token = lifecycleToken;

      if (typeof DME.requestPermission === 'function') {
        pendingEnable = Promise.resolve()
          .then(function () {
            return DME.requestPermission();
          })
          .then(function (state) {
            pendingEnable = null;
            if (state !== 'granted' || token !== lifecycleToken) {
              return false;
            }
            attachListener();
            return listening;
          })
          .catch(function () {
            pendingEnable = null;
            return false;
          });
        return pendingEnable;
      }

      attachListener();
      return Promise.resolve(listening);
    }

    function draw(ctx, dt, reduceMotion) {
      var stepDt = typeof dt === 'number' && Number.isFinite(dt) && dt > 0 ? dt : 0;
      var reduced = Boolean(reduceMotion);

      if (flakes.length === 0 || sessionRemaining <= 0) {
        flakes.length = 0;
        sessionRemaining = 0;
        return;
      }

      sessionRemaining -= stepDt;
      if (sessionRemaining <= 0) {
        sessionRemaining = 0;
        flakes.length = 0;
        return;
      }

      var writeIdx = 0;
      for (var i = 0; i < flakes.length; i++) {
        var f = flakes[i];
        f.age += stepDt;

        if (!reduced) {
          f.y += f.vy * stepDt;
          f.x += Math.sin(f.age * f.swayFreq + f.phase) * f.swayAmp * stepDt;
          if (f.x < 16) {
            f.x += SCENE_W - 32;
          } else if (f.x > SCENE_W - 16) {
            f.x -= SCENE_W - 32;
          }

          if (f.y > SCENE_H + 20) {
            if (sessionRemaining > 1.25 && f.age < f.ttl) {
              f.y = -12 + ((f.y - (SCENE_H + 20)) % 36);
              f.x = randRange(24, SCENE_W - 24);
            } else {
              continue;
            }
          }
        }

        if (f.age < f.ttl) {
          flakes[writeIdx++] = f;
        }
      }
      flakes.length = writeIdx;

      if (!ctx || flakes.length === 0) {
        return;
      }

      var tailFade = clamp(sessionRemaining / 0.9, 0, 1);

      ctx.save();
      try {
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.globalCompositeOperation = 'source-over';

        for (var j = 0; j < flakes.length; j++) {
          var item = flakes[j];
          var lifeProgress = clamp(item.age / item.ttl, 0, 1);
          var fadeIn = clamp(item.age / 0.2, 0.35, 1);
          var fadeOut = 1 - Math.pow(lifeProgress, 2.4);
          var alpha = clamp(item.baseAlpha * fadeIn * fadeOut * tailFade, 0, 1);

          if (alpha <= 0.01) {
            continue;
          }

          ctx.globalAlpha = alpha;
          ctx.fillStyle = item.color;
          if (reduced) {
            ctx.shadowBlur = 0;
          } else {
            ctx.shadowColor = item.color;
            ctx.shadowBlur = 6;
          }
          ctx.font = item.size + 'px ' + FONT_STACK;
          ctx.fillText(item.glyph, item.x, item.y);
        }
      } finally {
        ctx.restore();
      }
    }

    function clearSensorScalars() {
      lastShakeMs = -Infinity;
      hasPrevG = false;
      prevGx = 0;
      prevGy = 0;
      prevGz = 0;
    }

    function reset() {
      flakes.length = 0;
      sessionRemaining = 0;
      clearSensorScalars();
    }

    function dispose() {
      lifecycleToken += 1;
      pendingEnable = null;
      if (listening && target && typeof target.removeEventListener === 'function') {
        target.removeEventListener('devicemotion', onDeviceMotion, false);
      }
      listening = false;
      reset();
    }

    return {
      trigger: trigger,
      draw: draw,
      reset: reset,
      enableShake: enableShake,
      dispose: dispose
    };
  }

  global.TreeSnow = {
    create: create
  };
})(typeof window !== 'undefined' ? window : globalThis);
