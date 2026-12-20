/* HuiFeng EXTRA. Pure JS, shared by Photoshop UXP and the Qt JS runtime.
 * Coordinates are in pixels. H (4) bristles, D (2) transport, L (1) sheen.
 * Reconstructing a stroke from a layer gives an estimate, never stylus telemetry.
 */
var HuiFeng = (function () {
  "use strict";
  function sat(x) {
    return x < 0 ? 0 : x > 1 ? 1 : x;
  }
  function rand(seed) {
    return function () {
      seed = (1664525 * seed + 1013904223) >>> 0;
      return seed / 4294967296;
    };
  }

  // Thin a subsampled binary mask without cutting corners. A chamfer transform
  // retains nib radius even after a stroke has been reduced to a chain.
  function recover(mask, w, h) {
    var scale = Math.max(2, Math.ceil(Math.max(w, h) / 600));
    var W = Math.ceil(w / scale) + 2,
      H = Math.ceil(h / scale) + 2,
      n = W * H;
    var d = new Float32Array(n),
      a = new Uint8Array(n),
      erode = new Int32Array(n);
    var edge = new Uint8Array(n),
      offset = [-W, 1 - W, 1, W + 1, W, W - 1, -1, -1 - W];
    var x, y, i, k, j, t;
    for (y = 0; y < h; y++)
      for (x = 0; x < w; x++) {
        if (mask[y * w + x] > 0.24) a[(1 + Math.floor(y / scale)) * W + 1 + Math.floor(x / scale)] = 1;
      }
    for (i = W + 1; i < n - W - 1; i++)
      if (a[i]) d[i] = Math.min(d[i - 1] + 1, d[i - W] + 1, d[i - W - 1] + 1.414, d[i - W + 1] + 1.414);
    for (i = n - W - 2; i > W; i--)
      if (a[i])
        d[i] = Math.min(d[i], d[i + 1] + 1, d[i + W] + 1, d[i + W + 1] + 1.414, d[i + W - 1] + 1.414);
    var changed = 1;
    while (changed) {
      changed = 0;
      for (var phase = 0; phase < 2; phase++) {
        var num = 0;
        for (i = W + 1; i < n - W - 1; i++)
          if (a[i]) {
            var u = a[i - W],
              r = a[i + 1],
              b = a[i + W],
              l = a[i - 1];
            if (phase ? u * r * l || u * b * l : u * r * b || r * b * l) continue;
            var count = 0,
              transitions = 0,
              prev = a[i - 1 - W];
            for (k = 0; k < 8; k++) {
              var bit = a[i + offset[k]];
              count += bit;
              transitions += bit * (1 - prev);
              prev = bit;
            }
            if (count >= 2 && count <= 6 && transitions === 1) erode[num++] = i;
          }
        for (j = 0; j < num; j++) a[erode[j]] = 0;
        changed += num;
      }
    }
    // Store undirected edges, skipping diagonal shortcuts at L bends.
    var degree = new Uint8Array(n);
    for (i = W + 1; i < n - W - 1; i++)
      if (a[i])
        for (k = 0; k < 8; k++) {
          if (!a[i + offset[k]]) continue;
          if (k % 2 && (a[i + offset[k - 1]] || a[i + offset[(k + 1) % 8]])) continue;
          edge[i] |= 1 << k;
          degree[i]++;
        }
    var paths = [];
    for (phase = 0; phase < 2; phase++)
      for (i = W + 1; i < n - W - 1; i++) {
        if (!edge[i] || (!phase && degree[i] !== 1)) continue;
        while (edge[i]) {
          var path = [],
            pos = i;
          for (;;) {
            path.push([
              ((pos % W) - 0.5) * scale,
              (Math.floor(pos / W) - 0.5) * scale,
              Math.max(0.7, (d[pos] - 0.36) * scale),
            ]);
            if (!edge[pos]) break;
            for (k = 0; k < 8; k++) if (edge[pos] & (1 << k)) break;
            edge[pos] ^= 1 << k;
            pos += offset[k];
            edge[pos] ^= 1 << (k + 4) % 8;
            if (degree[pos] > 2) {
              path.push([
                ((pos % W) - 0.5) * scale,
                (Math.floor(pos / W) - 0.5) * scale,
                d[pos] * scale,
              ]);
              break;
            }
          }
          if (path.length < 3) continue;
          for (t = 0; t < 3; t++) {
            var smoothed = path.slice();
            for (j = 1; j < path.length - 1; j++) {
              smoothed[j] = [];
              for (k = 0; k < 3; k++)
                smoothed[j][k] = 0.25 * (path[j - 1][k] + 2 * path[j][k] + path[j + 1][k]);
            }
            path = smoothed;
          }
          paths.push(path);
        }
      }
    return paths;
  }

  // A saturated tuft has many hairs. Each has its own tip, ink reservoir and
  // four damped elastic spans. The ferrule is pinned. Local bonds are symmetric.
  function bristles(paths, w, h, N, load) {
    var ink = new Float32Array(w * h),
      rng = rand(4727),
      links = 4,
      stride = 3 * (links + 1);
    var state = new Float32Array(N * stride),
      velocity = new Float32Array(N * stride);
    var u = [],
      v = [],
      short = [],
      wet = [],
      oldX = [],
      oldY = [],
      reserve = [],
      pairs = [];
    var px = new Float32Array(N),
      py = new Float32Array(N);
    var n, m, k, j;
    for (n = 0; n < N; n++) {
      var cluster = Math.floor(n / 4),
        angle = cluster * 2.399963,
        rr = Math.sqrt((cluster + 0.5) / (N / 4));
      u[n] = Math.cos(angle) * rr + (rng() - 0.5) * 0.145;
      v[n] = Math.sin(angle) * rr + (rng() - 0.5) * 0.145;
      short[n] = rr * rr * 0.14 + rng() * 0.038;
      wet[n] = 0.26 + 0.74 * rng();
      for (m = 0; m < n; m++) {
        var dx = u[n] - u[m],
          dy = v[n] - v[m],
          dist = Math.sqrt(dx * dx + dy * dy);
        if (dist < 0.19) pairs.push(n, m, dist);
      }
    }
    function line(x, y, X, Y, r, q) {
      var x0 = Math.max(0, Math.floor(Math.min(x, X) - r)),
        x1 = Math.min(w - 1, Math.ceil(Math.max(x, X) + r));
      var y0 = Math.max(0, Math.floor(Math.min(y, Y) - r)),
        y1 = Math.min(h - 1, Math.ceil(Math.max(y, Y) + r));
      var dx = X - x,
        dy = Y - y,
        inv = 1 / (dx * dx + dy * dy + 0.000001);
      for (var b = y0; b <= y1; b++)
        for (var a = x0; a <= x1; a++) {
          var f = sat(((a - x) * dx + (b - y) * dy) * inv),
            ax = a - x - dx * f,
            ay = b - y - dy * f;
          var z = 1 - (ax * ax + ay * ay) / (r * r);
          if (z > 0) ink[a + b * w] += z * q * (1 - ink[a + b * w]);
        }
    }
    for (var g = 0; g < paths.length; g++) {
      var path = paths[g],
        peak = 1,
        head = 0;
      for (j = 0; j < path.length; j++) peak = Math.max(peak, path[j][2]);
      for (n = 0; n < N; n++) {
        oldX[n] = NaN;
        reserve[n] = load * (0.6 + 0.55 * wet[n]);
      }
      for (j = 0; j < path.length; j++) {
        var p = path[j],
          prev = path[j ? j - 1 : 0],
          next = path[Math.min(path.length - 1, j + 1)];
        var tx = next[0] - prev[0],
          ty = next[1] - prev[1],
          theta = Math.atan2(ty, tx);
        if (!j) head = theta;
        var delta = Math.atan2(Math.sin(theta - head), Math.cos(theta - head));
        head += delta * 0.42;
        var turn = sat(Math.abs(delta) * 1.35),
          cs = Math.cos(head),
          sn = Math.sin(head);
        var R = p[2],
          pressure = p.length > 5 ? p[5] : sat(R / peak),
          lift = sat((prev[2] - R) / (0.05 * peak));
        var collapse = 0.12 * turn + 0.08 * lift + 0.035 * pressure * pressure;
        var spread = R * (1 - collapse),
          rootZ = peak * (1.75 - 0.6 * pressure);
        // The handle leans in the tilt direction. Roll rotates the individual
        // roots and their reservoirs about that handle, not the writing path.
        var rolling = p[7] != null,
          roll = rolling ? p[7] : 0;
        var rc = Math.cos(roll),
          rs = Math.sin(roll);
        var leanX = p[3] || 0,
          leanY = p[4] || 0;
        var lean = Math.sqrt(leanX * leanX + leanY * leanY);
        var hx = leanX / (lean || 1),
          hy = leanY / (lean || 1);
        // Only pose-aware recordings opt into the new contact model.
        // Legacy 7-field recordings and layer reconstructions retain their shape.
        var skew = p.length > 7 ? 0.19 * sat((lean - 0.035) / 0.92) * pressure : 0;
        for (n = 0; n < N; n++) {
          var base = n * stride,
            tip = base + 3 * links;
          var rootU = u[n] * rc - v[n] * rs,
            rootV = u[n] * rs + v[n] * rc;
          var tuftU = rootU,
            tuftV = rootV;
          if (rolling) {
            // A slightly flattened tuft shows twist even with constant tilt.
            var pinch = 0.16 * pressure * u[n];
            tuftU -= rc * pinch;
            tuftV -= rs * pinch;
          }
          var side = (tuftU * hx + tuftV * hy) * skew;
          tuftU += side * hx;
          tuftV += side * hy;
          var along = (tuftU * cs + tuftV * sn) * 0.2;
          var ax = p[0] + peak * (0.37 + (p[3] || 0)),
            ay = p[1] + peak * (-0.58 + (p[4] || 0));
          state[base] = ax + rootU * peak * 0.54;
          state[base + 1] = ay + rootV * peak * 0.54;
          state[base + 2] = rootZ;
          var endX =
            p[0] - R * (p[3] || 0) * 0.2 + (tuftU - along * cs) * spread - 0.33 * (p[0] - prev[0]);
          var endY =
            p[1] - R * (p[4] || 0) * 0.2 + (tuftV - along * sn) * spread - 0.33 * (p[1] - prev[1]);
          var endZ = peak * (short[n] - 0.6 * pressure);
          for (k = 1; k <= links; k++) {
            var f = k / links,
              idx = base + k * 3;
            for (var dim = 0; dim < 3; dim++) {
              var a = idx + dim,
                target = state[base + dim] * (1 - f) + f * (dim === 0 ? endX : dim === 1 ? endY : endZ);
              if (dim === 2) target += peak * pressure * 0.5 * f * (1 - f);
              if (!j) {
                state[a] = target;
                velocity[a] = 0;
              } else {
                var bend =
                  state[a - 3] -
                  state[a] +
                  (k < links ? state[a + 3] - state[a] : (target - state[base + dim]) / links);
                velocity[a] =
                  velocity[a] * 0.28 + (target - state[a]) * (0.78 - 0.22 * f) + bend * 0.12;
                state[a] += velocity[a];
              }
            }
            var ex = state[idx] - state[idx - 3],
              ey = state[idx + 1] - state[idx - 2],
              ez = state[idx + 2] - state[idx - 1];
            var stress = Math.max(
              0,
              1 - (peak * 0.58) / Math.sqrt(ex * ex + ey * ey + ez * ez + 0.0001),
            );
            state[idx] -= ex * stress;
            state[idx + 1] -= ey * stress;
            state[idx + 2] -= ez * stress;
            if (state[idx + 2] < 0) {
              state[idx + 2] = 0;
              velocity[idx + 2] = 0;
            }
          }
          px[n] = py[n] = 0;
        }
        for (k = 0; k < pairs.length; k += 3) {
          n = pairs[k];
          m = pairs[k + 1];
          var i = (n + 1) * stride - 3,
            b = (m + 1) * stride - 3;
          if (state[i + 2] > 0.1 || state[b + 2] > 0.1) continue;
          var x = state[b] - state[i],
            y = state[b + 1] - state[i + 1],
            len = Math.sqrt(x * x + y * y);
          var tension =
            0.044 *
            sat(1 - (0.73 * spread * pairs[k + 2]) / (len + 0.001)) *
            sat(reserve[n] + reserve[m] + turn);
          px[n] += x * tension;
          py[n] += y * tension;
          px[m] -= x * tension;
          py[m] -= y * tension;
        }
        for (n = 0; n < N; n++) {
          tip = (n + 1) * stride - 3;
          var X = (state[tip] += px[n]),
            Y = (state[tip + 1] += py[n]);
          if (state[tip + 2] > 0.1) {
            oldX[n] = NaN;
            continue;
          }
          var contact = sat(1.4 - 1.35 * (u[n] * u[n] + v[n] * v[n]));
          var weight = sat(0.97 * reserve[n] + 0.18 * wet[n] + 0.18 * contact + 0.18 * turn - 0.17);
          // As a tuft runs out of ink, the outside hairs leave narrower tracks.
          // Contact recovers near the core and on the compressed side of a turn.
          var damp = sat(0.8 * reserve[n] + contact + 0.6 * turn + 0.5 * lift);
          var radius = 0.56 + (R / Math.sqrt(N)) * (0.31 + 0.35 * wet[n]) * (0.38 + 0.62 * damp);
          weight *= 0.53 + 0.47 * damp;
          if (weight > 0.09)
            line(isNaN(oldX[n]) ? X : oldX[n], isNaN(oldX[n]) ? Y : oldY[n], X, Y, radius, weight);
          oldX[n] = X;
          oldY[n] = Y;
          reserve[n] = Math.max(
            0,
            reserve[n] - 0.0028 * weight * (p[6] || 1) + 0.0015 * load * contact,
          );
        }
      }
    }
    return ink;
  }

  // Resample in image space. Tilt is normalized to the 60-degree working range.
  // Rows: x, y, pressure, tiltX, tiltY, timestamp (ms), nominal diameter,
  // optional image-space barrel angle (degrees, null when unavailable).
  function penPaths(strokes) {
    var out = [];
    for (var i = 0; i < strokes.length; i++) {
      var rows = strokes[i],
        path = [];
      for (var j = 0; j < rows.length; j++) {
        var b = rows[j],
          a = rows[j ? j - 1 : 0];
        var dx = b[0] - a[0],
          dy = b[1] - a[1],
          dist = Math.sqrt(dx * dx + dy * dy);
        var count = Math.max(1, Math.ceil(dist / Math.min(4, Math.max(1, b[6] * 0.035))));
        var posed = b.length > 7,
          valid = posed && b[7] != null && isFinite(b[7]);
        var start = valid && a[7] != null && isFinite(a[7]) ? a[7] : b[7];
        // Short-arc interpolation across +/-180. Subdivide in-place twists too.
        var sweep = valid ? ((((b[7] - start + 540) % 360) + 360) % 360) - 180 : 0;
        count = Math.max(count, Math.ceil(Math.abs(sweep) / 5));
        var speed = Math.min(2.5, Math.max(0.35, dist / Math.max(1, b[5] - a[5])));
        for (var k = 1; k <= count; k++) {
          var t = k / count,
            p = sat(a[2] + t * (b[2] - a[2]));
          var pressure = Math.max(0.018, p),
            radius = 0.5 * b[6] * (0.012 + 0.988 * Math.pow(pressure, 0.86));
          var sample = [
            a[0] + dx * t,
            a[1] + dy * t,
            radius,
            (a[3] + (b[3] - a[3]) * t) / 60,
            (a[4] + (b[4] - a[4]) * t) / 60,
            pressure,
            speed,
          ];
          if (posed) sample.push(valid ? ((start + t * sweep) * Math.PI) / 180 : null);
          path.push(sample);
        }
      }
      if (path.length) out.push(path);
    }
    return out;
  }
  function Sheet(w, h, mask, mode, options) {
    var n = w * h;
    this.w = w;
    this.h = h;
    this.mode = mode;
    this.options = options || {};
    this.water = new Float32Array(n);
    this.free = new Float32Array(n);
    this.fixed = new Float32Array(n);
    this.grain = new Float32Array(n);
    this.steps = 0;
    var rng = rand(9215),
      load = this.options.load || 0.78;
    var recorded = !!(mode & 4 && this.options.strokes && this.options.strokes.length);
    var paths = mode & 4 ? (recorded ? penPaths(this.options.strokes) : recover(mask, w, h)) : [];
    this.pathCount = paths.length;
    var hair = paths.length ? bristles(paths, w, h, this.options.hairs || 192, load) : null;
    for (var i = 0; i < n; i++) {
      var tone = recorded ? hair[i] : mask[i];
      this.grain[i] = rng();
      if (!tone) continue;
      // Preserve the observed contour. At isolated dots with no recoverable
      // direction use the original mask rather than inventing a stroke.
      var density = 1;
      if (hair && !recorded) {
        // Sparse contact furrows inside a tuft are different from gaps in the
        // recovered skeleton. Fade to original ink where no tuft passed.
        var local = 0;
        for (var u = -4; u <= 4; u += 2)
          for (var v = -4; v <= 4; v += 2) {
            if ((i % w) + u < 0 || (i % w) + u >= w || i + v * w < 0 || i + v * w >= n) continue;
            local += hair[i + u + v * w];
          }
        density = 1 - 0.66 * sat(local / 20) * (1 - Math.sqrt(hair[i]));
      }
      var ink = tone * density;
      if (!(mode & 3)) {
        this.fixed[i] = ink;
        continue;
      }
      this.fixed[i] = ink * 0.46;
      this.free[i] = ink * 0.54;
      this.water[i] = sat((0.43 + 0.64 * load) * Math.sqrt(ink) * (0.93 + 0.12 * this.grain[i]));
    }
  }

  // Operator splitting: each horizontal and vertical bond exchanges a symmetric
  // fraction of water and suspended pigment. No mass crosses the canvas boundary.
  Sheet.prototype.tick = function () {
    var w = this.w,
      h = this.h,
      n = w * h,
      W = this.water,
      P = this.free,
      F = this.fixed,
      G = this.grain;
    var gain = this.options.spread || 1,
      evap = this.options.evap || 0.021;
    var off = this.steps % 2,
      wet = false,
      i,
      j;
    if (this.mode & 2) {
      for (var axis = 0; axis < 2; axis++) {
        var gap = axis ? w : 1,
          stop = n - gap,
          conductance = (axis ? 0.226 : 0.32) * gain;
        for (var z = 0; z < stop; z++) {
          i = off ? stop - 1 - z : z;
          j = i + gap;
          if (W[i] + W[j] < 0.0005 || (!axis && j % w === 0)) continue;
          var c = Math.min(0.47, conductance * (0.31 + 0.64 * (G[i] + G[j])));
          var flow = (W[i] - W[j]) * c;
          W[i] -= flow;
          W[j] += flow;
          var diff = (P[i] - P[j]) * c * 0.45;
          var drift = flow * (flow > 0 ? P[i] : P[j]) * 0.4;
          var flux = diff + drift;
          P[i] -= flux;
          P[j] += flux;
        }
      }
    }
    for (i = 0; i < n; i++)
      if (W[i] > 0 || P[i] > 0) {
        W[i] = Math.max(0, W[i] - evap * (0.8 + 0.39 * G[i]));
        if (W[i] > 0) wet = true;
        var bound = W[i] > 0 ? P[i] * (0.012 + 0.022 * G[i]) : P[i];
        P[i] -= bound;
        F[i] += bound;
      }
    this.steps++;
    return wet;
  };
  Sheet.prototype.advance = function (to) {
    while (this.steps < to) if (!this.tick()) break;
    return this;
  };
  Sheet.prototype.render = function () {
    var w = this.w,
      n = w * this.h,
      W = this.water,
      P = this.free,
      F = this.fixed,
      G = this.grain;
    var pixels = new Uint8Array(n * 4),
      shine = this.options.shine || 1;
    for (var i = 0; i < n; i++) {
      var q = P[i] + F[i];
      if (q <= 0.00001) continue;
      var wet = W[i],
        value = 15 + 9 * G[i];
      if (this.mode & 1 && wet > 0) {
        var nx =
          2.7 * ((i % w ? W[i - 1] : wet) - (i % w < w - 1 ? W[i + 1] : wet)) + 0.57 * (G[i] - 0.5);
        var ny =
          2.7 * ((i >= w ? W[i - w] : wet) - (i < n - w ? W[i + w] : wet)) +
          0.56 * (G[i > 0 ? i - 1 : i] - 0.5);
        // Slopes from adjacent fibre bundles, with a broader specular lobe
        // than the individual grains. Avoid a periodic screen on solid ink.
        var left = i % w ? G[i - 1] : 0.5,
          right = i % w < w - 1 ? G[i + 1] : 0.5;
        var above = i >= w ? G[i - w] : 0.5,
          below = i < n - w ? G[i + w] : 0.5;
        nx = 0.48 * nx + 0.14 * (left - right);
        ny = 0.48 * ny + 0.11 * (above - below);
        var half = sat((0.928 - 0.24 * nx - 0.285 * ny) / Math.sqrt(1 + nx * nx + ny * ny));
        var spec = half * half;
        spec *= spec;
        spec *= spec;
        spec *= spec;
        spec *= spec;
        value += wet * wet * (shine * (66 * spec + 11) - 7);
      }
      // Saturated pigment becomes progressively more opaque with depth.
      var a = sat(q + q * (1 - q) * 0.37);
      var k = 4 * i,
        c = Math.min(250, Math.round(value));
      pixels[k] = c;
      pixels[k + 1] = c;
      pixels[k + 2] = c;
      pixels[k + 3] = Math.round(255 * a);
    }
    return pixels;
  };

  function raster(bytes, width, height, components, w, h, left, top, mode, options) {
    if (
      !(w > 0 && h > 0 && w * h <= 16777216) ||
      left < 0 ||
      top < 0 ||
      left + width > w ||
      top + height > h ||
      (components !== 3 && components !== 4) ||
      width * height * components !== bytes.length
    )
      throw Error("Unexpected pixel dimensions");
    var mask = new Float32Array(w * h),
      count = 0;
    for (var y = 0; y < height; y++)
      for (var x = 0; x < width; x++) {
        var index = components * (y * width + x),
          a = components === 4 ? bytes[index + 3] / 255 : 1;
        var tone = a * sat((255 - (bytes[index] + bytes[index + 1] + bytes[index + 2]) / 3) / 232);
        mask[(top + y) * w + left + x] = tone;
        if (tone > 0.05) count++;
      }
    if (!count) throw Error("未检测到深色墨迹，请选中带笔画的像素图层。");
    return new Sheet(w, h, mask, mode, options);
  }
  return { penPaths: penPaths, Sheet: Sheet, raster: raster, recover: recover, bristles: bristles };
})();
