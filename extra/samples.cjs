// A synthetic hooked stroke with a high-pressure turn and an accelerating lift.
// With --raw emit eight RGBA wet samples, three drying frames and a L8 contact map.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const path = require("node:path");
const hf = vm.runInThisContext(
  fs.readFileSync(path.join(__dirname, "engine.js"), "utf8") + "\nHuiFeng;",
);
const w = 320,
  h = 320,
  raw = process.argv.includes("--raw");
const mask = new Float32Array(w * h),
  stroke = [];
function cubic(a, b, c, d, n) {
  for (let i = stroke.length ? 1 : 0; i <= n; i++) {
    const t = i / n,
      u = 1 - t;
    const coords = a.map(
      (v, j) => u * u * u * v + 3 * t * u * u * b[j] + 3 * t * t * u * c[j] + t * t * t * d[j],
    );
    stroke.push([...coords, 12, -17, stroke.length * 5, 72]);
  }
}
cubic([54, 62, 0.04], [74, 39, 0.7], [98, 47, 0.8], [94, 84, 0.69], 34);
cubic([94, 84, 0.69], [87, 239, 0.66], [51, 263, 1], [176, 261, 0.95], 92);
cubic([176, 261, 0.95], [258, 261, 1], [269, 255, 0.99], [264, 230, 0.92], 46);
cubic([264, 230, 0.92], [258, 204, 0.46], [251, 176, 0.23], [250, 123, 0], 30);
for (const [x, y, r] of hf.penPaths([stroke])[0]) {
  for (let j = Math.floor(y - r - 1); j <= y + r + 1; j++)
    for (let i = Math.floor(x - r - 1); i <= x + r + 1; i++) {
      const k = i + w * j;
      mask[k] = Math.max(mask[k], Math.min(1, r + 0.5 - Math.hypot(x - i, y - j)));
    }
}
const sum = (a) => a.reduce((x, y) => x + y, 0);
const mass = (s) => sum(s.free) + sum(s.fixed);
const buf = (bytes) => Buffer.from(bytes);
const wet = [],
  dry = [],
  timeline = [];
for (let i = 0; i < 8; i++) {
  const s = new hf.Sheet(w, h, mask, i, { strokes: [stroke], hairs: 192 });
  const m = mass(s),
    water = sum(s.water);
  assert(m > 5000 && (s.pathCount === 1) === Boolean(i & 4));
  s.advance(5);
  assert(sum(s.water) <= water);
  assert(s.free.every((x) => x >= 0) && s.water.every((x) => x >= 0));
  const spill = s.free.some((p, k) => p > 0 && !mask[k]);
  if (!(i & 4)) assert.equal(spill, Boolean(i & 2));
  wet.push(buf(s.render()));
  if (raw) process.stdout.write(wet[i]);
  if (i === 7) timeline.push(wet[i], buf(s.advance(23).render()));
  dry.push(buf(s.advance(65).render()));
  assert.equal(sum(s.water) + sum(s.free), 0);
  assert(Math.abs(mass(s) - m) < m * 1e-5);
  if (i & 1) assert.deepEqual(dry[i], dry[i - 1]);
  if (i === 7) timeline.push(dry[i]);
  if (!raw)
    console.log(
      i.toString(2).padStart(3, "0"),
      "pigment error",
      Math.abs(mass(s) - m).toExponential(2),
    );
  for (let j = 0; j < i; j++) assert(!wet[j].equals(wet[i]));
}
assert(hf.recover(mask, w, h).length > 0);
const image = hf.raster(wet[0], w, h, 4, w, h, 0, 0, 7, { hairs: 384 });
assert(image.pathCount > 0 && sum(image.water) > 0);
assert.throws(() => hf.raster(new Uint8Array(16), 2, 2, 4, 2, 2, 0, 0, 7, {}));
assert.deepEqual(wet[7], buf(new hf.Sheet(w, h, mask, 7, { strokes: [stroke] }).advance(5).render()));
if (raw) {
  for (const frame of timeline) process.stdout.write(frame);
  const tip = hf.bristles([[[256, 256, 221]]], 512, 512, 384, 0.95);
  process.stdout.write(Uint8Array.from(tip, (x) => Math.round(x * 255)));
} else console.log("PASS: 8 modes, mass, water, dry sheen, layer recovery, determinism");
