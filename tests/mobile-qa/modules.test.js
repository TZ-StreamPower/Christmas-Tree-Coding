'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const ROOT = path.resolve(__dirname, '..', '..');
const SPARKS_SRC = fs.readFileSync(path.join(ROOT, 'src', 'antigravity', 'sparks.js'), 'utf8');
const SNOW_SRC = fs.readFileSync(path.join(ROOT, 'src', 'antigravity', 'snow.js'), 'utf8');

function createSandbox(overrides = {}) {
  const listeners = new Map();
  let addListenerCalls = 0;
  let removeListenerCalls = 0;

  const sandbox = {
    Math,
    Number,
    Boolean,
    Promise,
    Date,
    performance: { now: () => 1000 },
    isSecureContext: true,
    addEventListener(type, handler) {
      addListenerCalls += 1;
      if (!listeners.has(type)) {
        listeners.set(type, new Set());
      }
      listeners.get(type).add(handler);
    },
    removeEventListener(type, handler) {
      removeListenerCalls += 1;
      if (listeners.has(type)) {
        listeners.get(type).delete(handler);
      }
    },
    __dispatch(type, event) {
      const set = listeners.get(type);
      if (!set) return;
      for (const fn of Array.from(set)) {
        fn(event);
      }
    },
    __listenerCount(type) {
      return listeners.has(type) ? listeners.get(type).size : 0;
    },
    get __addListenerCalls() {
      return addListenerCalls;
    },
    get __removeListenerCalls() {
      return removeListenerCalls;
    },
    ...overrides
  };

  sandbox.window = sandbox;
  sandbox.globalThis = sandbox;
  vm.runInNewContext(SPARKS_SRC, sandbox, { filename: 'sparks.js' });
  vm.runInNewContext(SNOW_SRC, sandbox, { filename: 'snow.js' });
  return sandbox;
}

function createMockCanvasContext() {
  const stack = [];
  const calls = [];
  return {
    fillStyle: '#13579b',
    shadowColor: '#fedcba',
    shadowBlur: 4,
    globalAlpha: 0.63,
    font: '13px serif',
    textAlign: 'left',
    textBaseline: 'alphabetic',
    globalCompositeOperation: 'screen',
    save() {
      stack.push({
        fillStyle: this.fillStyle,
        shadowColor: this.shadowColor,
        shadowBlur: this.shadowBlur,
        globalAlpha: this.globalAlpha,
        font: this.font,
        textAlign: this.textAlign,
        textBaseline: this.textBaseline,
        globalCompositeOperation: this.globalCompositeOperation
      });
    },
    restore() {
      assert.ok(stack.length > 0, 'ctx.restore() called without matching ctx.save()');
      Object.assign(this, stack.pop());
    },
    fillText(glyph, x, y) {
      calls.push({
        glyph,
        x,
        y,
        fillStyle: this.fillStyle,
        alpha: this.globalAlpha,
        shadowBlur: this.shadowBlur
      });
    },
    __stack: stack,
    __calls: calls
  };
}

test('TreeSparks: exposes create() returning emit, draw, reset without own timers', () => {
  const env = createSandbox({
    requestAnimationFrame() {
      throw new Error('Must not create own animation loop');
    },
    setInterval() {
      throw new Error('Must not create own interval timer');
    }
  });
  assert.equal(typeof env.TreeSparks.create, 'function');
  const sparks = env.TreeSparks.create();
  assert.deepEqual(Object.keys(sparks).sort(), ['draw', 'emit', 'reset']);
});

test('TreeSparks: single tap emits 6-10 ASCII sparks and preserves canvas state', () => {
  const env = createSandbox();
  const sparks = env.TreeSparks.create();

  for (let trial = 0; trial < 15; trial++) {
    sparks.reset();
    sparks.emit({ x: 480, y: 640, count: 1 });
    const ctx = createMockCanvasContext();
    sparks.draw(ctx, 0.016, false);

    assert.ok(
      ctx.__calls.length >= 6 && ctx.__calls.length <= 10,
      `Expected 6..10 ASCII sparks, received ${ctx.__calls.length}`
    );
    for (const call of ctx.__calls) {
      assert.match(call.glyph, /^[\x21-\x7E]+$/, 'Spark glyph must be printable ASCII');
      assert.ok(Math.hypot(call.x - 480, call.y - 640) < 60, 'Spark originates near tap point');
    }

    assert.equal(ctx.__stack.length, 0, 'Canvas save/restore stack must return to 0');
    assert.equal(ctx.fillStyle, '#13579b');
    assert.equal(ctx.shadowColor, '#fedcba');
    assert.equal(ctx.shadowBlur, 4);
    assert.equal(ctx.globalAlpha, 0.63);
    assert.equal(ctx.font, '13px serif');
    assert.equal(ctx.textAlign, 'left');
    assert.equal(ctx.textBaseline, 'alphabetic');
    assert.equal(ctx.globalCompositeOperation, 'screen');
  }
});

test('TreeSparks: every 8th tap erupts golden star shower from tree top (540, 200)', () => {
  const env = createSandbox();
  const sparks = env.TreeSparks.create();

  // Implicit count tracking across 8 taps
  for (let i = 1; i <= 7; i++) {
    sparks.emit({ x: 300, y: 900 });
  }
  sparks.draw(createMockCanvasContext(), 2.4, false); // let taps 1..7 dissipate

  sparks.emit({ x: 300, y: 900 }); // 8th tap
  const ctx = createMockCanvasContext();
  sparks.draw(ctx, 0.016, false);

  assert.ok(ctx.__calls.length >= 38 && ctx.__calls.length <= 42);
  const goldColors = new Set(['#ffd76a', '#ffe699', '#fff4cc', '#ffbf3f']);
  const treeTopGold = ctx.__calls.filter(
    (c) => goldColors.has(c.fillStyle) && Math.hypot(c.x - 540, c.y - 200) < 40
  );
  assert.equal(treeTopGold.length, 32, '32 golden star shower particles erupt from (540, 200)');
});

test('TreeSparks: 40 consecutive taps cap particles at <= 96 and dissipate within 2.4s', () => {
  const env = createSandbox();
  const sparks = env.TreeSparks.create();

  for (let i = 1; i <= 40; i++) {
    sparks.emit({ x: 300 + (i % 9) * 50, y: 360 + (i % 7) * 80, count: i });
    const frameCtx = createMockCanvasContext();
    sparks.draw(frameCtx, 0.008, false);
    assert.ok(
      frameCtx.__calls.length <= 96,
      `Particle count exceeded 96 on tap ${i}: ${frameCtx.__calls.length}`
    );
  }

  // Advance to 2.4s after final tap: all particles must dissipate completely
  const expiredCtx = createMockCanvasContext();
  sparks.draw(expiredCtx, 2.4, false);
  assert.equal(expiredCtx.__calls.length, 0, 'All sparks must dissipate within 2.4 seconds');
});

test('TreeSparks: reduceMotion draws brief static stars and reset() leaves zero residue', () => {
  const env = createSandbox();
  const sparks = env.TreeSparks.create();

  sparks.emit({ x: 520, y: 700, count: 8 });
  const frameA = createMockCanvasContext();
  const frameB = createMockCanvasContext();
  sparks.draw(frameA, 0.04, true);
  sparks.draw(frameB, 0.04, true);

  assert.ok(frameA.__calls.length > 0);
  assert.equal(frameA.__calls.length, frameB.__calls.length);
  for (let i = 0; i < frameA.__calls.length; i++) {
    assert.equal(frameA.__calls[i].x, frameB.__calls[i].x, 'Reduced motion star X must be static');
    assert.equal(frameA.__calls[i].y, frameB.__calls[i].y, 'Reduced motion star Y must be static');
    assert.equal(frameA.__calls[i].shadowBlur, 0);
  }

  const afterBrief = createMockCanvasContext();
  sparks.draw(afterBrief, 0.7, true);
  assert.equal(afterBrief.__calls.length, 0, 'Reduced motion static stars fade out briefly');

  // Replay reset leaves zero residue immediately
  sparks.emit({ x: 540, y: 500, count: 8 });
  sparks.reset();
  const afterReset = createMockCanvasContext();
  sparks.draw(afterReset, 0.016, false);
  assert.equal(afterReset.__calls.length, 0, 'No residue after reset()');
});

test('TreeSnow: manual trigger works anytime, caps at <= 80 flakes, finishes within 5s', () => {
  const env = createSandbox({ DeviceMotionEvent: undefined });
  const snow = env.TreeSnow.create();

  snow.trigger();
  snow.trigger();
  snow.trigger();

  const ctx = createMockCanvasContext();
  snow.draw(ctx, 0.016, false);
  assert.equal(ctx.__calls.length, 80, 'Snowflakes capped at 80');
  for (const call of ctx.__calls) {
    assert.match(call.glyph, /^[\x21-\x7E]+$/, 'Snow glyph must be printable ASCII');
  }
  assert.equal(ctx.__stack.length, 0, 'Canvas state stack restored');
  assert.equal(ctx.fillStyle, '#13579b');

  // Step to 5.0 seconds total
  const endCtx = createMockCanvasContext();
  snow.draw(endCtx, 5.0, false);
  assert.equal(endCtx.__calls.length, 0, 'Snowfall must end within 5 seconds');
});

test('TreeSnow: reduceMotion disables snowflake drifting and falling motion', () => {
  const env = createSandbox({ DeviceMotionEvent: undefined });
  const snow = env.TreeSnow.create();

  snow.trigger();
  const f1 = createMockCanvasContext();
  const f2 = createMockCanvasContext();
  snow.draw(f1, 0.05, true);
  snow.draw(f2, 0.25, true);

  assert.equal(f1.__calls.length, 80);
  assert.equal(f2.__calls.length, 80);
  for (let i = 0; i < 80; i++) {
    assert.equal(f1.__calls[i].x, f2.__calls[i].x, 'Flake X must not drift when reduceMotion=true');
    assert.equal(f1.__calls[i].y, f2.__calls[i].y, 'Flake Y must not fall when reduceMotion=true');
  }
});

test('TreeSnow: iOS explicit permission granted, 2s shake cooldown, duplicate enable, dispose', async () => {
  let clockMs = 5000;
  let permissionPrompts = 0;
  const env = createSandbox({
    performance: { now: () => clockMs },
    DeviceMotionEvent: {
      async requestPermission() {
        permissionPrompts += 1;
        return 'granted';
      }
    }
  });

  const snow = env.TreeSnow.create();

  // Concurrent + repeated enableShake() calls must not duplicate permission prompt or listener
  const [ok1, ok2] = await Promise.all([snow.enableShake(), snow.enableShake()]);
  const ok3 = await snow.enableShake();
  assert.equal(ok1, true);
  assert.equal(ok2, true);
  assert.equal(ok3, true);
  assert.equal(permissionPrompts, 1, 'iOS requestPermission called once');
  assert.equal(env.__addListenerCalls, 1, 'addEventListener called once');
  assert.equal(env.__listenerCount('devicemotion'), 1);

  // Resting gravity (~9.81 m/s^2) must not false-trigger snow
  env.__dispatch('devicemotion', {
    acceleration: { x: 0.2, y: -0.1, z: 0.3 },
    accelerationIncludingGravity: { x: 0, y: 0, z: 9.81 }
  });
  const idleCtx = createMockCanvasContext();
  snow.draw(idleCtx, 0.016, false);
  assert.equal(idleCtx.__calls.length, 0);

  // First shake triggers snow
  env.__dispatch('devicemotion', {
    acceleration: { x: 17.5, y: 2.0, z: 1.0 }
  });
  const activeCtx = createMockCanvasContext();
  snow.draw(activeCtx, 0.016, false);
  assert.equal(activeCtx.__calls.length, 80);

  // Fast-forward animation to end snow, then shake within 2s cooldown (1.8s < 2.0s)
  snow.draw(createMockCanvasContext(), 5.0, false);
  clockMs += 1800;
  env.__dispatch('devicemotion', {
    acceleration: { x: 20, y: 0, z: 0 }
  });
  const cooldownCtx = createMockCanvasContext();
  snow.draw(cooldownCtx, 0.016, false);
  assert.equal(cooldownCtx.__calls.length, 0, 'Shake within 2s cooldown must be ignored');

  // After 2.0s total cooldown elapsed, shake triggers again
  clockMs += 250;
  env.__dispatch('devicemotion', {
    acceleration: { x: 20, y: 0, z: 0 }
  });
  const afterCooldownCtx = createMockCanvasContext();
  snow.draw(afterCooldownCtx, 0.016, false);
  assert.equal(afterCooldownCtx.__calls.length, 80, 'Shake after 2s cooldown triggers snowfall');

  // dispose() removes devicemotion listener and clears active snow
  snow.dispose();
  assert.equal(env.__listenerCount('devicemotion'), 0, 'dispose() must remove devicemotion listener');
  clockMs += 4000;
  env.__dispatch('devicemotion', {
    acceleration: { x: 25, y: 0, z: 0 }
  });
  const postDisposeCtx = createMockCanvasContext();
  snow.draw(postDisposeCtx, 0.016, false);
  assert.equal(postDisposeCtx.__calls.length, 0, 'No shake response after dispose()');
});

test('TreeSnow: Android no-popup path, iOS denial/rejection, and missing-sensor fallback', async () => {
  // 1. Android path (DeviceMotionEvent exists without requestPermission)
  const androidEnv = createSandbox({
    DeviceMotionEvent: function DeviceMotionEvent() {}
  });
  const androidSnow = androidEnv.TreeSnow.create();
  assert.equal(await androidSnow.enableShake(), true);
  assert.equal(androidEnv.__listenerCount('devicemotion'), 1);
  androidEnv.__dispatch('devicemotion', {
    accelerationIncludingGravity: { x: 24, y: 0, z: 9.81 }
  });
  const androidCtx = createMockCanvasContext();
  androidSnow.draw(androidCtx, 0.016, false);
  assert.equal(androidCtx.__calls.length, 80);
  androidSnow.dispose();

  // 2. iOS denied path
  const deniedEnv = createSandbox({
    DeviceMotionEvent: {
      async requestPermission() {
        return 'denied';
      }
    }
  });
  const deniedSnow = deniedEnv.TreeSnow.create();
  assert.equal(await deniedSnow.enableShake(), false);
  assert.equal(deniedEnv.__listenerCount('devicemotion'), 0);
  deniedSnow.trigger(); // manual trigger remains available
  const deniedManualCtx = createMockCanvasContext();
  deniedSnow.draw(deniedManualCtx, 0.016, false);
  assert.equal(deniedManualCtx.__calls.length, 80);

  // 3. iOS thrown error path
  const errorEnv = createSandbox({
    DeviceMotionEvent: {
      async requestPermission() {
        throw new Error('NotAllowedError');
      }
    }
  });
  const errorSnow = errorEnv.TreeSnow.create();
  assert.equal(await errorSnow.enableShake(), false);
  assert.equal(errorEnv.__listenerCount('devicemotion'), 0);

  // 4. Missing sensor / null payload graceful handling
  const noSensorEnv = createSandbox({ DeviceMotionEvent: undefined });
  const noSensorSnow = noSensorEnv.TreeSnow.create();
  assert.equal(await noSensorSnow.enableShake(), false);
  assert.equal(noSensorEnv.__listenerCount('devicemotion'), 0);
});
