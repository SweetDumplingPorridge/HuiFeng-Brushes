// Optional, local Node accelerator for Krita. Input is a single JSON header
// and raw pixel bytes over stdin. Nothing is written to disk.
const fs = require("node:fs");
const vm = require("node:vm");
const path = require("node:path");
const kernel = vm.runInThisContext(
  fs.readFileSync(path.join(__dirname, "engine.js"), "utf8") + "\nHuiFeng;",
);
const source = fs.readFileSync(0),
  end = source.indexOf(10);
const [opts, ticks] = JSON.parse(source.subarray(0, end).toString("ascii"));
const { width: w, height: h, mode } = opts;
const paper = kernel.raster(source.subarray(end + 1), w, h, 4, w, h, 0, 0, mode, opts);
for (const tick of ticks) process.stdout.write(paper.advance(tick).render());
