/* Live virtual try-on: face landmarks are processed locally in the browser. */
const video = document.getElementById('tryonVideo');
const canvas = document.getElementById('tryonCanvas');
const stage = document.getElementById('tryonStage');
const startButton = document.getElementById('tryonStart');
const stopButton = document.getElementById('tryonStop');
const statusNode = document.getElementById('tryonStatus');
const placeholder = document.getElementById('tryonPlaceholder');
const liveBadge = document.getElementById('tryonLiveBadge');
const frameSelect = document.getElementById('tryonFrame');
const sizeInput = document.getElementById('frameSize');
const sizeValue = document.getElementById('frameSizeValue');

if (video && canvas && stage && startButton) {
  const context = canvas.getContext('2d');
  let stream = null;
  let landmarker = null;
  let frameRequest = 0;
  let lastVideoTime = -1;
  let viewWidth = 0;
  let viewHeight = 0;
  let pixelRatio = 1;
  let userScale = 1;

  function setStatus(message, state) {
    const nextState = state || 'ready';
    if (statusNode.textContent !== message) statusNode.textContent = message;
    if (statusNode.dataset.state !== nextState) statusNode.dataset.state = nextState;
  }

  function resizeCanvas() {
    const bounds = stage.getBoundingClientRect();
    if (!bounds.width || !bounds.height) return;
    viewWidth = bounds.width;
    viewHeight = bounds.height;
    pixelRatio = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.round(viewWidth * pixelRatio);
    canvas.height = Math.round(viewHeight * pixelRatio);
    context.setTransform(pixelRatio, 0, 0, pixelRatio, 0, 0);
  }

  function pointAt(landmarks, index) {
    const point = landmarks[index];
    if (!point || !video.videoWidth || !video.videoHeight) return null;
    const scale = Math.max(viewWidth / video.videoWidth, viewHeight / video.videoHeight);
    const drawnWidth = video.videoWidth * scale;
    const drawnHeight = video.videoHeight * scale;
    return {
      x: point.x * drawnWidth + (viewWidth - drawnWidth) / 2,
      y: point.y * drawnHeight + (viewHeight - drawnHeight) / 2
    };
  }

  function midpoint(a, b) {
    return { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 };
  }

  function roundedLens(x, y, width, height, radius, shape) {
    const left = x - width / 2;
    const top = y - height / 2;
    context.beginPath();
    if (shape === 'round') {
      context.ellipse(x, y, width / 2, height / 2, 0, 0, Math.PI * 2);
    } else if (shape === 'aviator') {
      context.moveTo(left + radius, top);
      context.lineTo(left + width - radius, top);
      context.quadraticCurveTo(left + width, top, left + width, top + radius);
      context.lineTo(left + width * .88, top + height * .72);
      context.quadraticCurveTo(x, top + height * 1.12, left + width * .12, top + height * .72);
      context.lineTo(left, top + radius);
      context.quadraticCurveTo(left, top, left + radius, top);
    } else {
      context.roundRect(left, top, width, height, shape === 'square' ? Math.max(2, radius * .3) : radius);
    }
    context.closePath();
  }

  function drawGlasses(landmarks) {
    const outerA = pointAt(landmarks, 33);
    const innerA = pointAt(landmarks, 133);
    const innerB = pointAt(landmarks, 362);
    const outerB = pointAt(landmarks, 263);
    const earA = pointAt(landmarks, 234);
    const earB = pointAt(landmarks, 454);
    if (!outerA || !innerA || !innerB || !outerB) return false;

    const eyes = [midpoint(outerA, innerA), midpoint(innerB, outerB)].sort((a, b) => a.x - b.x);
    const leftEye = eyes[0];
    const rightEye = eyes[1];
    const dx = rightEye.x - leftEye.x;
    const dy = rightEye.y - leftEye.y;
    const eyeDistance = Math.hypot(dx, dy);
    if (eyeDistance < 10) return false;

    const centerX = (leftEye.x + rightEye.x) / 2;
    const centerY = (leftEye.y + rightEye.y) / 2;
    const lensWidth = eyeDistance * .84 * userScale;
    const lensHeight = eyeDistance * (frameSelect.value === 'aviator' ? .70 : .51) * userScale;
    const lensOffset = eyeDistance * .51 * userScale;
    const frameSize = Math.max(2.4, eyeDistance * .047 * userScale);
    const shape = frameSelect.value;
    const isGold = shape === 'aviator';
    const frameColor = isGold ? '#d7bd7a' : '#192a34';

    context.save();
    context.translate(centerX, centerY);
    context.rotate(Math.atan2(dy, dx));
    context.lineCap = 'round';
    context.lineJoin = 'round';

    // دسته‌ها پشت قاب قرار می‌گیرند و با زاویه صورت تغییر می‌کنند.
    const leftEar = earA && earB ? (earA.x < earB.x ? earA : earB) : null;
    const rightEar = earA && earB ? (earA.x < earB.x ? earB : earA) : null;
    const angle = Math.atan2(dy, dx);
    const cos = Math.cos(angle);
    const sin = Math.sin(angle);
    const localPoint = point => ({
      x: (point.x - centerX) * cos + (point.y - centerY) * sin,
      y: -(point.x - centerX) * sin + (point.y - centerY) * cos
    });
    const leftArm = leftEar ? localPoint(leftEar) : { x: -eyeDistance * .86, y: -lensHeight * .18 };
    const rightArm = rightEar ? localPoint(rightEar) : { x: eyeDistance * .86, y: -lensHeight * .18 };
    context.lineWidth = frameSize * .72;
    context.strokeStyle = isGold ? 'rgba(205,176,112,.92)' : 'rgba(17,31,40,.94)';
    context.beginPath();
    context.moveTo(-lensOffset - lensWidth * .48, -lensHeight * .12);
    context.lineTo(Math.min(-lensOffset - lensWidth * .52, leftArm.x), leftArm.y * .72);
    context.moveTo(lensOffset + lensWidth * .48, -lensHeight * .12);
    context.lineTo(Math.max(lensOffset + lensWidth * .52, rightArm.x), rightArm.y * .72);
    context.stroke();

    for (const eyeX of [-lensOffset, lensOffset]) {
      roundedLens(eyeX, 0, lensWidth, lensHeight, lensHeight * .22, shape);
      const lensGradient = context.createLinearGradient(eyeX - lensWidth / 2, -lensHeight / 2, eyeX + lensWidth / 2, lensHeight / 2);
      lensGradient.addColorStop(0, 'rgba(191,224,235,.17)');
      lensGradient.addColorStop(.52, 'rgba(235,242,238,.055)');
      lensGradient.addColorStop(1, isGold ? 'rgba(220,193,133,.18)' : 'rgba(148,191,208,.12)');
      context.fillStyle = lensGradient;
      context.fill();
      context.shadowColor = 'rgba(0,0,0,.3)';
      context.shadowBlur = frameSize * .9;
      context.lineWidth = frameSize;
      context.strokeStyle = frameColor;
      context.stroke();
      context.shadowBlur = 0;
      context.lineWidth = Math.max(1, frameSize * .22);
      context.strokeStyle = isGold ? 'rgba(255,236,184,.88)' : 'rgba(206,225,229,.72)';
      context.stroke();
    }

    const bridgeStart = -lensOffset + lensWidth * .48;
    const bridgeEnd = lensOffset - lensWidth * .48;
    context.beginPath();
    context.moveTo(bridgeStart, -lensHeight * .14);
    context.quadraticCurveTo(0, -lensHeight * .29, bridgeEnd, -lensHeight * .14);
    context.lineWidth = frameSize * .8;
    context.strokeStyle = frameColor;
    context.stroke();
    context.beginPath();
    context.moveTo(bridgeStart, -lensHeight * .14 - frameSize * .18);
    context.quadraticCurveTo(0, -lensHeight * .29 - frameSize * .18, bridgeEnd, -lensHeight * .14 - frameSize * .18);
    context.lineWidth = Math.max(1, frameSize * .2);
    context.strokeStyle = isGold ? 'rgba(255,236,184,.85)' : 'rgba(206,225,229,.65)';
    context.stroke();

    context.restore();
    return true;
  }

  function renderLoop() {
    if (!stream || video.readyState < HTMLMediaElement.HAVE_CURRENT_DATA) {
      frameRequest = requestAnimationFrame(renderLoop);
      return;
    }
    if (video.currentTime !== lastVideoTime) {
      lastVideoTime = video.currentTime;
      context.clearRect(0, 0, viewWidth, viewHeight);
      const result = landmarker.detectForVideo(video, performance.now());
      const landmarks = result.faceLandmarks && result.faceLandmarks[0];
      if (landmarks) {
        context.save();
        context.translate(viewWidth, 0);
        context.scale(-1, 1);
        drawGlasses(landmarks);
        context.restore();
        setStatus('چهره شناسایی شد؛ برای بهترین هم‌ترازی رو به دوربین بمانید.');
      } else {
        setStatus('چهره پیدا نشد؛ نور را بیشتر کنید و مستقیم رو به دوربین بمانید.');
      }
    }
    frameRequest = requestAnimationFrame(renderLoop);
  }

  async function getLandmarker() {
    if (landmarker) return landmarker;
    setStatus('در حال آماده‌سازی مدل تشخیص چهره…');
    const vision = await import('https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14/vision_bundle.mjs');
    const files = await vision.FilesetResolver.forVisionTasks('https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14/wasm');
    landmarker = await vision.FaceLandmarker.createFromOptions(files, {
      baseOptions: { modelAssetPath: new URL('assets/face_landmarker.task', document.baseURI).href },
      runningMode: 'VIDEO',
      numFaces: 1,
      minFaceDetectionConfidence: .55,
      minFacePresenceConfidence: .55,
      minTrackingConfidence: .55
    });
    return landmarker;
  }

  async function startCamera() {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      setStatus('دوربین فقط روی اتصال امن HTTPS یا localhost در دسترس است.', 'error');
      return;
    }
    startButton.disabled = true;
    startButton.textContent = 'در حال آماده‌سازی…';
    try {
      stream = await navigator.mediaDevices.getUserMedia({
        audio: false,
        video: { facingMode: 'user', width: { ideal: 1280 }, height: { ideal: 720 } }
      });
      video.srcObject = stream;
      await video.play();
      resizeCanvas();
      await getLandmarker();
      placeholder.hidden = true;
      liveBadge.hidden = false;
      stopButton.disabled = false;
      startButton.textContent = 'پرو زنده فعال است';
      setStatus('دوربین روشن است؛ صورت خود را در مرکز تصویر قرار دهید.');
      lastVideoTime = -1;
      renderLoop();
    } catch (error) {
      stopTracks();
      const permissionDenied = error && (error.name === 'NotAllowedError' || error.name === 'PermissionDeniedError');
      setStatus(permissionDenied ? 'اجازه دوربین داده نشد؛ از تنظیمات مرورگر دسترسی را فعال کنید.' : 'راه‌اندازی پرو زنده ناموفق بود؛ اتصال اینترنت و اجازه دوربین را بررسی کنید.', 'error');
      startButton.disabled = false;
      startButton.textContent = 'تلاش دوباره';
    }
  }

  function stopTracks() {
    if (frameRequest) cancelAnimationFrame(frameRequest);
    frameRequest = 0;
    if (stream) stream.getTracks().forEach(track => track.stop());
    stream = null;
    video.srcObject = null;
    context.clearRect(0, 0, viewWidth, viewHeight);
    liveBadge.hidden = true;
    placeholder.hidden = false;
    stopButton.disabled = true;
    startButton.disabled = false;
    startButton.textContent = 'شروع پرو زنده';
    setStatus('دوربین خاموش است؛ تصویر ذخیره یا ارسال نشده است.');
  }

  sizeInput.addEventListener('input', () => {
    userScale = Number(sizeInput.value) / 100;
    sizeValue.value = `${new Intl.NumberFormat('fa-IR').format(Number(sizeInput.value))}٪`;
    sizeValue.textContent = sizeValue.value;
  });
  frameSelect.addEventListener('change', () => {
    setStatus(stream ? 'مدل فریم تغییر کرد؛ هم‌ترازی زنده ادامه دارد.' : 'مدل فریم انتخاب شد. برای نمایش زنده دوربین را روشن کنید.');
  });
  startButton.addEventListener('click', startCamera);
  stopButton.addEventListener('click', stopTracks);
  window.addEventListener('resize', resizeCanvas, { passive: true });
  if ('ResizeObserver' in window) new ResizeObserver(resizeCanvas).observe(stage);
  document.addEventListener('visibilitychange', () => {
    if (document.hidden && stream) stopTracks();
  });
  const tryOnPage = document.querySelector('[data-route="tryon-page"]');
  if (tryOnPage && 'MutationObserver' in window) {
    new MutationObserver(() => {
      if (!tryOnPage.classList.contains('active') && stream) stopTracks();
    }).observe(tryOnPage, { attributes: true, attributeFilter: ['class'] });
  }
  window.addEventListener('pagehide', stopTracks, { once: true });
}
