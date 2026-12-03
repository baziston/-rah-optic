/* ============================================================
   Rah Optic — صحنه سه‌بعدی هیرو
   موتور رندر اختصاصی روی Canvas 2D (بدون وابستگی بیرونی).
   عینک به‌صورت هندسه واقعی ساخته می‌شود، با نورپردازی و بازتاب.
   ============================================================ */
(function () {
  'use strict';

  var canvas = document.getElementById('hero3dCanvas');
  var hero = document.getElementById('hero3d');
  if (!canvas || !hero) return;

  // The same 3D model is rendered as a softly blurred, scroll-aware page backdrop.
  document.body.appendChild(canvas);

  var ctx = canvas.getContext('2d', { alpha: true });
  if (!ctx) return;

  var reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ---------------- بردارها ---------------- */
  function sub(a, b) { return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]; }
  function cross(a, b) {
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  }
  function norm(a) {
    var l = Math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2]) || 1;
    return [a[0] / l, a[1] / l, a[2] / l];
  }
  function dot(a, b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }

  /* ---------------- هندسه ---------------- */

  // منحنی سوپرالپتیک (شکل عدسی عینک)
  function squircle(cx, cy, a, b, exp, count) {
    var pts = [];
    for (var i = 0; i < count; i++) {
      var t = (i / count) * Math.PI * 2;
      var ct = Math.cos(t), st = Math.sin(t);
      var x = Math.sign(ct) * Math.pow(Math.abs(ct), exp) * a;
      var y = Math.sign(st) * Math.pow(Math.abs(st), exp) * b;
      pts.push([cx + x, cy + y, 0]);
    }
    return pts;
  }

  // حلقه‌های مقطع لوله
  function makeRings(pts, radius, radial, closed) {
    var n = pts.length, rings = [];
    for (var i = 0; i < n; i++) {
      var prev = pts[(i - 1 + n) % n], next = pts[(i + 1) % n];
      if (!closed) {
        prev = pts[Math.max(0, i - 1)];
        next = pts[Math.min(n - 1, i + 1)];
      }
      var t = norm(sub(next, prev));
      var up = Math.abs(t[1]) > 0.9 ? [1, 0, 0] : [0, 1, 0];
      var u = norm(cross(t, up));
      var v = norm(cross(t, u));
      var ring = [];
      for (var j = 0; j < radial; j++) {
        var ang = (j / radial) * Math.PI * 2;
        var c = Math.cos(ang) * radius, s = Math.sin(ang) * radius;
        ring.push([
          pts[i][0] + u[0] * c + v[0] * s,
          pts[i][1] + u[1] * c + v[1] * s,
          pts[i][2] + u[2] * c + v[2] * s
        ]);
      }
      rings.push(ring);
    }
    return rings;
  }

  // ساخت وجوه چهارضلعی از حلقه‌ها
  function facesFromRings(rings, radial, closed, tone) {
    var faces = [], n = rings.length;
    var last = closed ? n : n - 1;
    for (var i = 0; i < last; i++) {
      var A = rings[i], B = rings[(i + 1) % n];
      for (var j = 0; j < radial; j++) {
        var k = (j + 1) % radial;
        var quad = [A[j], A[k], B[k], B[j]];
        // نرمال از روش نیوول
        var nx = 0, ny = 0, nz = 0;
        for (var q = 0; q < 4; q++) {
          var p0 = quad[q], p1 = quad[(q + 1) % 4];
          nx += (p0[1] - p1[1]) * (p0[2] + p1[2]);
          ny += (p0[2] - p1[2]) * (p0[0] + p1[0]);
          nz += (p0[0] - p1[0]) * (p0[1] + p1[1]);
        }
        faces.push({ p: quad, n: norm([nx, ny, nz]), tone: tone });
      }
    }
    return faces;
  }

  // مسیر بزی‌ه سه‌جمله‌ای برای دسته‌ها
  function bezier3(p0, p1, p2, p3, count) {
    var out = [];
    for (var i = 0; i < count; i++) {
      var t = i / (count - 1), mt = 1 - t;
      var x = mt * mt * mt * p0[0] + 3 * mt * mt * t * p1[0] + 3 * mt * t * t * p2[0] + t * t * t * p3[0];
      var y = mt * mt * mt * p0[1] + 3 * mt * mt * t * p1[1] + 3 * mt * t * t * p2[1] + t * t * t * p3[1];
      var z = mt * mt * mt * p0[2] + 3 * mt * mt * t * p1[2] + 3 * mt * t * t * p2[2] + t * t * t * p3[2];
      out.push([x, y, z]);
    }
    return out;
  }

  var TONE_GOLD = [206, 174, 112];
  var TONE_DARK = [92, 84, 70];
  var LENS_CX = 1.06;
  var LENS_A = 1.0, LENS_B = 0.72;

  var model = { faces: [], lenses: [], particles: [] };

  (function buildModel() {
    var sides = [-1, 1];

    // حلقه‌های دور عدسی
    sides.forEach(function (side) {
      var curve = squircle(side * LENS_CX, 0, LENS_A, LENS_B, 0.52, 56);
      var rings = makeRings(curve, 0.055, 7, true);
      model.faces = model.faces.concat(facesFromRings(rings, 7, true, TONE_GOLD));
      model.lenses.push({ pts: curve, side: side });
    });

    // لبه جلویی نازک‌تر برای حس ضخامت و برش نور
    sides.forEach(function (side) {
      var front = squircle(side * LENS_CX, 0, LENS_A - 0.055, LENS_B - 0.055, 0.52, 56);
      for (var fi = 0; fi < front.length; fi++) front[fi][2] = 0.062;
      var frontRings = makeRings(front, 0.016, 5, true);
      model.faces = model.faces.concat(facesFromRings(frontRings, 5, true, TONE_GOLD));

      var back = squircle(side * LENS_CX, 0, LENS_A - 0.055, LENS_B - 0.055, 0.52, 56);
      for (var bi = 0; bi < back.length; bi++) back[bi][2] = -0.062;
      var backRings = makeRings(back, 0.016, 5, true);
      model.faces = model.faces.concat(facesFromRings(backRings, 5, true, TONE_DARK));
    });

    // دسته‌های عینک (به سمت عقب)
    sides.forEach(function (side) {
      var x0 = side * (LENS_CX + LENS_A - 0.02);
      var arm = bezier3(
        [x0, 0.16, -0.02],
        [side * (LENS_CX + LENS_A + 0.12), 0.10, -0.75],
        [side * (LENS_CX + LENS_A - 0.06), -0.10, -1.55],
        [side * (LENS_CX + LENS_A - 0.22), -0.40, -2.0],
        26
      );
      var armRings = makeRings(arm, 0.036, 6, false);
      model.faces = model.faces.concat(facesFromRings(armRings, 6, false, TONE_DARK));
    });

    // پل بینی
    var bridge = bezier3(
      [-0.10, 0.20, 0.02],
      [-0.05, 0.34, 0.04],
      [0.05, 0.34, 0.04],
      [0.10, 0.20, 0.02],
      12
    );
    model.faces = model.faces.concat(facesFromRings(makeRings(bridge, 0.038, 6, false), 6, false, TONE_GOLD));

    // پدهای بینی
    [-1, 1].forEach(function (side) {
      var pad = bezier3(
        [side * 0.16, 0.10, 0.01],
        [side * 0.20, -0.02, 0.03],
        [side * 0.22, -0.10, 0.05],
        [side * 0.24, -0.16, 0.06],
        7
      );
      model.faces = model.faces.concat(facesFromRings(makeRings(pad, 0.026, 5, false), 5, false, TONE_DARK));
    });

    // ذرات معلق
    for (var i = 0; i < 56; i++) {
      model.particles.push({
        x: (Math.random() - 0.5) * 7.4,
        y: (Math.random() - 0.5) * 3.4,
        z: (Math.random() - 0.5) * 3.2 - 0.6,
        r: 0.6 + Math.random() * 1.6,
        ph: Math.random() * Math.PI * 2
      });
    }
  })();

  /* ---------------- وضعیت صحنه ---------------- */
  var W = 0, H = 0, DPR = 1, cx = 0, cy = 0, focal = 1, camZ = 8;
  var targetCx = 0, targetCy = 0, targetFocal = 1;
  var scrollFramePending = false;

  var cam = {
    rotX: 0.05, rotY: 0.30,
    targetX: 0.05, targetY: 0.30,
    velX: 0, velY: 0,
    dragging: false, lastX: 0, lastY: 0, moved: false,
    pointerX: 0, pointerY: 0,
    pointerTargetX: 0, pointerTargetY: 0,
    pointerSeen: false,
    scrollX: 0, scrollY: 0,
    scrollProgress: 0
  };

  var running = true;
  var visible = true;
  var ready = false;
  var lastFrame = 0;
  var FRAME_MS = 1000 / (window.innerWidth <= 900 ? 40 : 55); // سقف نرخ فریم برای مصرف کمتر باتری

  function clamp(value, min, max) { return Math.max(min, Math.min(max, value)); }

  function updateScrollPose() {
    var narrow = W <= 900;
    var page = document.querySelector('.site-page.active');
    var sections = page ? Array.prototype.filter.call(page.children, function (child) {
      return child.tagName === 'SECTION' && child.getBoundingClientRect().height > 0;
    }) : [];
    var position = 0;
    var viewportCenter = H * 0.52;

    if (sections.length > 1) {
      var centers = sections.map(function (section) {
        var rect = section.getBoundingClientRect();
        return rect.top + rect.height / 2;
      });
      if (viewportCenter >= centers[centers.length - 1]) {
        position = sections.length - 1;
      } else {
        for (var i = 0; i < centers.length - 1; i++) {
          if (viewportCenter <= centers[i + 1]) {
            var span = Math.max(1, centers[i + 1] - centers[i]);
            position = i + clamp((viewportCenter - centers[i]) / span, 0, 1);
            break;
          }
        }
      }
      position /= sections.length - 1;
    } else if (sections.length === 1) {
      var onlyRect = sections[0].getBoundingClientRect();
      position = clamp((viewportCenter - onlyRect.top) / Math.max(onlyRect.height, H), 0, 1);
    }

    // پیشرفت کل صفحه (برای سفر نرم مدل در طول سایت)
    var docMax = Math.max(1, document.documentElement.scrollHeight - H);
    var docTop = window.scrollY || document.documentElement.scrollTop || 0;
    cam.scrollProgress = clamp(docTop / docMax, 0, 1);

    if (reduceMotion) position = 0;

    // مسیر حرکت: قوس افقی + بالا و پایین + تنفس اندازه
    var angle = (position + 0.5) * Math.PI * 2;
    targetCx = W * (0.5 + (narrow ? 0.22 : 0.34) * Math.cos(angle));
    targetCy = H * (0.5 + 0.27 * Math.sin(position * Math.PI * 2 - Math.PI / 2));
    var widthBreath = 0.82 + 0.24 * Math.sin(position * Math.PI * 2);
    var targetWidth = Math.min(W * (narrow ? 0.74 : 0.52), narrow ? 430 : 660) * widthBreath;
    targetFocal = (targetWidth / 4.44) * camZ;

    // اسکرول، مدل را دور محور افقی می‌چرخاند و کمی عقب می‌برد
    cam.scrollY = (position - 0.5) * 1.35 + (cam.scrollProgress - 0.5) * 0.3;
    cam.scrollX = Math.sin(position * Math.PI * 2) * 0.3;
  }

  function resize() {
    W = Math.max(1, window.innerWidth);
    H = Math.max(1, window.innerHeight);
    if (W < 40 || H < 40) return;
    DPR = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.round(W * DPR);
    canvas.height = Math.round(H * DPR);
    ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
    FRAME_MS = 1000 / (W <= 900 ? 40 : 55);
    updateScrollPose();
    cx = targetCx;
    cy = targetCy;
    focal = targetFocal;
    ready = true;
  }

  function scheduleScrollPose() {
    if (scrollFramePending) return;
    scrollFramePending = true;
    requestAnimationFrame(function () {
      scrollFramePending = false;
      updateScrollPose();
    });
  }

  /* ---------------- رنگ با کش ---------------- */
  var colorCache = new Map();
  function rgb(r, g, b) {
    r = r > 255 ? 255 : r < 0 ? 0 : r | 0;
    g = g > 255 ? 255 : g < 0 ? 0 : g | 0;
    b = b > 255 ? 255 : b < 0 ? 0 : b | 0;
    var key = (r << 16) | (g << 8) | b;
    var v = colorCache.get(key);
    if (v) return v;
    v = 'rgb(' + r + ',' + g + ',' + b + ')';
    colorCache.set(key, v);
    return v;
  }

  var LIGHT = norm([-0.42, 0.66, 0.86]);
  var HALF = norm([LIGHT[0], LIGHT[1], LIGHT[2] + 1]);

  function shade(n, tone, out) {
    var d = dot(n, LIGHT);
    if (d < 0) d = 0;
    var s = dot(n, HALF);
    if (s < 0) s = 0;
    var spec = Math.pow(s, 26) * 210;
    var fres = Math.pow(1 - Math.abs(n[2]), 3) * 46;
    var k = 0.17 + 0.78 * d;
    out[0] = tone[0] * k + spec + fres * 1.0;
    out[1] = tone[1] * k + spec + fres * 0.86;
    out[2] = tone[2] * k + spec + fres * 0.6;
  }

  /* ---------------- رندر ---------------- */
  var tmpShade = [0, 0, 0];

  function render(time) {
    ctx.clearRect(0, 0, W, H);

    var t = time * 0.001;
    var poseEase = reduceMotion ? 1 : 0.13;
    cx += (targetCx - cx) * poseEase;
    cy += (targetCy - cy) * poseEase;
    focal += (targetFocal - focal) * poseEase;

    // موس: دنبال کردن نرم موقعیت نشانگر در کل صفحه
    var pointerEase = reduceMotion ? 1 : 0.085;
    cam.pointerX += (cam.pointerTargetX - cam.pointerX) * pointerEase;
    cam.pointerY += (cam.pointerTargetY - cam.pointerY) * pointerEase;

    // حرکت خودکار، اسکرول و موس روی هم سوار می‌شوند
    if (!cam.dragging) {
      cam.rotY += cam.velY;
      cam.rotX += cam.velX;
      cam.velY *= 0.94;
      cam.velX *= 0.94;
      var autoY = Math.sin(t * 0.32) * 0.14 + cam.scrollY + cam.pointerX * 0.34;
      var autoX = Math.sin(t * 0.47) * 0.04 + cam.scrollX - cam.pointerY * 0.2;
      cam.rotY += (autoY - cam.rotY) * 0.05;
      cam.rotX += (autoX - cam.rotX) * 0.05;
    } else {
      cam.rotY += (cam.targetY - cam.rotY) * 0.25;
      cam.rotX += (cam.targetX - cam.rotX) * 0.25;
    }
    // محدود کردن چرخش عمودی
    if (cam.rotX > 0.7) cam.rotX = 0.7;
    if (cam.rotX < -0.7) cam.rotX = -0.7;

    var cyy = Math.cos(cam.rotY), syy = Math.sin(cam.rotY);
    var cxx = Math.cos(cam.rotX), sxx = Math.sin(cam.rotX);
    var floatY = Math.sin(t * 0.9) * 0.035;

    // پارالاکس نرم با حرکت موس
    var parallax = W <= 900 ? 8 : 26;
    var offsetX = cam.pointerX * parallax;
    var offsetY = cam.pointerY * parallax * 0.55;

    function project(p) {
      var x1 = p[0] * cyy + p[2] * syy;
      var z1 = -p[0] * syy + p[2] * cyy;
      var y2 = p[1] * cxx - z1 * sxx;
      var z2 = p[1] * sxx + z1 * cxx + floatY;
      var vz = camZ - z2;
      if (vz < 0.35) return null;
      var sc = focal / vz;
      return [cx + offsetX + x1 * sc, cy + offsetY - y2 * sc, z2];
    }

    // هاله نرم پشت مدل تا روی زمینه‌های روشن و تیره خوانا بماند
    var haloRadius = Math.max(W, H) * 0.46;
    var haloX = cx + offsetX, haloY = cy + offsetY;
    var halo = ctx.createRadialGradient(haloX, haloY, 0, haloX, haloY, haloRadius);
    halo.addColorStop(0, 'rgba(208, 176, 116, 0.15)');
    halo.addColorStop(0.45, 'rgba(148, 184, 206, 0.06)');
    halo.addColorStop(1, 'rgba(148, 184, 206, 0)');
    ctx.fillStyle = halo;
    ctx.fillRect(0, 0, W, H);

    // ذرات پس‌زمینه
    for (var i = 0; i < model.particles.length; i++) {
      var pa = model.particles[i];
      var pr = project([pa.x + Math.sin(t * 0.25 + pa.ph) * 0.14, pa.y + Math.cos(t * 0.21 + pa.ph) * 0.12, pa.z]);
      if (!pr) continue;
      var alpha = 0.06 + Math.max(0, (pr[2] + 2.2) / 5) * 0.3;
      ctx.fillStyle = 'rgba(214,184,124,' + alpha.toFixed(3) + ')';
      ctx.beginPath();
      ctx.arc(pr[0], pr[1], pa.r * (focal / (camZ - pr[2])) * 0.0055, 0, 6.2832);
      ctx.fill();
    }

    // آماده‌سازی وجوه
    var list = [];
    var faces = model.faces;
    for (var f = 0; f < faces.length; f++) {
      var face = faces[f];
      var pts = face.p, projected = [], ok = true, zsum = 0;
      for (var k = 0; k < 4; k++) {
        var pp = project(pts[k]);
        if (!pp) { ok = false; break; }
        projected.push(pp);
        zsum += pp[2];
      }
      if (!ok) continue;

      // نرمال چرخیده
      var n = face.n;
      var nx1 = n[0] * cyy + n[2] * syy;
      var nz1 = -n[0] * syy + n[2] * cyy;
      var ny2 = n[1] * cxx - nz1 * sxx;
      var nz2 = n[1] * sxx + nz1 * cxx;
      var rn = norm([nx1, ny2, nz2]);

      shade(rn, face.tone, tmpShade);
      list.push({
        a: projected,
        z: zsum / 4,
        c: rgb(tmpShade[0], tmpShade[1], tmpShade[2])
      });
    }

    // مرتب‌سازی دور به نزدیک
    list.sort(function (p, q) { return p.z - q.z; });

    // عدسی‌ها در لایه میانی رسم می‌شوند
    var lensSplit = -0.12;

    var drawnLens = false;
    for (var li = 0; li < list.length; li++) {
      var item = list[li];
      if (!drawnLens && item.z > lensSplit) {
        drawLenses(project);
        drawnLens = true;
      }
      ctx.beginPath();
      var q = item.a;
      ctx.moveTo(q[0][0], q[0][1]);
      ctx.lineTo(q[1][0], q[1][1]);
      ctx.lineTo(q[2][0], q[2][1]);
      ctx.lineTo(q[3][0], q[3][1]);
      ctx.closePath();
      ctx.fillStyle = item.c;
      ctx.fill();
    }
    if (!drawnLens) drawLenses(project);
  }

  function drawLenses(project) {
    for (var i = 0; i < model.lenses.length; i++) {
      var lens = model.lenses[i];
      var path = [], ok = true;
      for (var j = 0; j < lens.pts.length; j++) {
        var p = project(lens.pts[j]);
        if (!p) { ok = false; break; }
        path.push(p);
      }
      if (!ok || !path.length) continue;

      ctx.beginPath();
      ctx.moveTo(path[0][0], path[0][1]);
      for (var m = 1; m < path.length; m++) ctx.lineTo(path[m][0], path[m][1]);
      ctx.closePath();

      var gx = path[0][0], gy = path[0][1];
      var grad = ctx.createLinearGradient(gx, gy - 90, gx + 120, gy + 90);
      grad.addColorStop(0, 'rgba(176, 216, 236, 0.20)');
      grad.addColorStop(0.45, 'rgba(120, 170, 198, 0.10)');
      grad.addColorStop(0.72, 'rgba(214, 184, 124, 0.16)');
      grad.addColorStop(1, 'rgba(232, 210, 160, 0.22)');
      ctx.fillStyle = grad;
      ctx.fill();

      // خط نور روی شیشه
      ctx.beginPath();
      ctx.moveTo(path[Math.floor(path.length * 0.12)][0], path[Math.floor(path.length * 0.12)][1]);
      ctx.lineTo(path[Math.floor(path.length * 0.42)][0], path[Math.floor(path.length * 0.42)][1]);
      ctx.lineWidth = 1.2;
      ctx.strokeStyle = 'rgba(255, 244, 214, 0.22)';
      ctx.stroke();
    }
  }

  /* ---------------- حلقه حرکت ---------------- */
  var firstFrameDone = false;

  function loop(time) {
    if (!running || !visible) { lastFrame = 0; return; }
    if (time - lastFrame >= FRAME_MS) {
      lastFrame = time;
      if (ready) paint(time);
    }
    requestAnimationFrame(loop);
  }

  // رندر با ثبت اولین فریم موفق (تا آن لحظه تصویر پشتیبان پررنگ می‌ماند)
  function paint(time) {
    render(time);
    if (!firstFrameDone) {
      firstFrameDone = true;
      document.documentElement.classList.add('has-3d');
    }
  }

  /* ---------------- تعامل و چرخه عمر ---------------- */
  hero.addEventListener('pointerdown', function (e) {
    cam.dragging = true;
    cam.moved = false;
    cam.lastX = e.clientX;
    cam.lastY = e.clientY;
    hero.style.cursor = 'grabbing';
    if (hero.setPointerCapture) { try { hero.setPointerCapture(e.pointerId); } catch (err) {} }
  });

  // حرکت موس در کل صفحه مدل را دنبال می‌کند، نه فقط داخل هیرو
  window.addEventListener('pointermove', function (e) {
    cam.pointerSeen = true;
    cam.pointerTargetX = clamp(((e.clientX / Math.max(W, 1)) - 0.5) * 2, -1, 1);
    cam.pointerTargetY = clamp(((e.clientY / Math.max(H, 1)) - 0.5) * 2, -1, 1);
  }, { passive: true });
  window.addEventListener('pointerleave', function () {
    cam.pointerTargetX = 0;
    cam.pointerTargetY = 0;
  }, { passive: true });

  hero.addEventListener('pointermove', function (e) {
    if (!cam.dragging) return;
    var dx = e.clientX - cam.lastX;
    var dy = e.clientY - cam.lastY;
    if (Math.abs(dx) + Math.abs(dy) > 2) cam.moved = true;
    cam.lastX = e.clientX;
    cam.lastY = e.clientY;
    cam.targetY += dx * 0.006;
    cam.targetX += dy * 0.005;
    if (cam.targetX > 0.7) cam.targetX = 0.7;
    if (cam.targetX < -0.7) cam.targetX = -0.7;
  });

  function endDrag() {
    if (!cam.dragging) return;
    cam.dragging = false;
    cam.velY = (cam.targetY - cam.rotY) * 0.12;
    cam.velX = (cam.targetX - cam.rotX) * 0.12;
    cam.targetY = cam.rotY;
    cam.targetX = cam.rotX;
    hero.style.cursor = '';
  }
  hero.addEventListener('pointerup', endDrag);
  hero.addEventListener('pointercancel', endDrag);
  hero.addEventListener('pointerleave', endDrag);
  hero.style.touchAction = 'pan-y';

  if ('IntersectionObserver' in window) {
    var sceneRoot = document.querySelector('main') || hero;
    new IntersectionObserver(function (entries) {
      visible = entries[0].isIntersecting;
      if (visible) {
        scheduleResize();
        scheduleScrollPose();
        if (!reduceMotion) { lastFrame = 0; requestAnimationFrame(loop); }
      }
    }, { threshold: 0.02 }).observe(sceneRoot);
  }

  window.addEventListener('scroll', scheduleScrollPose, { passive: true });
  document.querySelectorAll('.site-page').forEach(function (page) {
    new MutationObserver(function () {
      scheduleResize();
      scheduleScrollPose();
    }).observe(page, { attributes: true, attributeFilter: ['class'] });
  });

  document.addEventListener('visibilitychange', function () {
    running = !document.hidden;
    if (running && !reduceMotion) { lastFrame = 0; requestAnimationFrame(loop); }
  });

  var resizeTimer = null;
  function scheduleResize() {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(function () {
      var wasReady = ready;
      resize();
      if (ready && (reduceMotion || !wasReady)) paint(reduceMotion ? 1200 : performance.now());
    }, 120);
  }

  window.addEventListener('resize', scheduleResize);
  window.addEventListener('orientationchange', scheduleResize);

  if ('ResizeObserver' in window) {
    // وقتی صفحه مخفی/نمایان می‌شود (تغییر مسیر داخلی) اندازه دوباره خوانده می‌شود
    new ResizeObserver(scheduleResize).observe(canvas);
  }

  resize();
  if (!ready) {
    // در بارگذاری اول ممکن است چیدمان هنوز کامل نشده باشد
    requestAnimationFrame(function () {
      resize();
      if (ready && reduceMotion) paint(1200);
    });
  }

  if (reduceMotion) {
    if (ready) paint(1200);
  } else {
    requestAnimationFrame(loop);
  }
})();
