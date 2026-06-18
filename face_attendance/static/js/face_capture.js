/**
 * face_capture.js — Webcam access, auto-scan, and attendance recognition
 * Used by: templates/face/mark.html
 */

let stream       = null;
let autoInterval = null;
const SCAN_INTERVAL_MS = 2000;  // auto-scan every 2 seconds
let isProcessing = false;

// ── Camera control ─────────────────────────────────────────

async function startCamera() {
  const status = document.getElementById('cameraStatus');

  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
    status.textContent = '❌ Camera API not supported';
    showToast('Browser does not support camera access. Use Chrome/Firefox.', 'error');
    return;
  }

  try {
    stream = await navigator.mediaDevices.getUserMedia({
      video: { width: { ideal: 640 }, height: { ideal: 480 }, facingMode: 'user' }
    });

    const video = document.getElementById('video');
    video.srcObject = stream;
    await video.play();

    status.textContent = '🟢 Camera active — scanning...';
    document.getElementById('btnStart').disabled   = true;
    document.getElementById('btnStop').disabled    = false;
    document.getElementById('btnCapture').disabled = false;
    document.getElementById('scanLine').style.display = 'block';

    // Start auto-scan if checkbox is checked
    if (document.getElementById('autoScan').checked) {
      startAutoScan();
    }

    // Listen for autoScan toggle
    document.getElementById('autoScan').addEventListener('change', e => {
      if (e.target.checked) {
        startAutoScan();
        status.textContent = '🟢 Camera active — auto-scanning...';
      } else {
        stopAutoScan();
        status.textContent = '🟢 Camera active — manual mode';
      }
    });

  } catch (err) {
    let msg = 'Camera error';
    if (err.name === 'NotAllowedError')  msg = '❌ Camera permission denied';
    if (err.name === 'NotFoundError')    msg = '❌ No camera found';
    if (err.name === 'NotReadableError') msg = '❌ Camera in use by another app';
    status.textContent = msg;
    showToast(msg, 'error');
  }
}

function stopCamera() {
  stopAutoScan();
  if (stream) stream.getTracks().forEach(t => t.stop());
  stream = null;

  const video = document.getElementById('video');
  video.srcObject = null;

  document.getElementById('cameraStatus').textContent = '⚠️ Camera off';
  document.getElementById('btnStart').disabled   = false;
  document.getElementById('btnStop').disabled    = true;
  document.getElementById('btnCapture').disabled = true;
  document.getElementById('scanLine').style.display = 'none';
}

function startAutoScan() {
  stopAutoScan();
  autoInterval = setInterval(captureAndRecognize, SCAN_INTERVAL_MS);
}

function stopAutoScan() {
  if (autoInterval) {
    clearInterval(autoInterval);
    autoInterval = null;
  }
}


// ── Capture frame & send to server ────────────────────────

async function captureAndRecognize() {
  if (isProcessing || !stream) return;
  isProcessing = true;

  const video  = document.getElementById('video');
  const canvas = document.getElementById('canvas');

  canvas.width  = video.videoWidth  || 640;
  canvas.height = video.videoHeight || 480;
  const ctx = canvas.getContext('2d');
  ctx.drawImage(video, 0, 0);

  const imageData = canvas.toDataURL('image/jpeg', 0.85);

  try {
    const response = await fetch('/face/api/recognize', {
      method:  'POST',
      headers: { 'Content-Type': 'application/json' },
      body:    JSON.stringify({ image: imageData }),
    });
    const result = await response.json();
    handleRecognitionResult(result);
  } catch (err) {
    console.error('Recognition error:', err);
  } finally {
    isProcessing = false;
  }
}


// ── Handle server result ───────────────────────────────────

function handleRecognitionResult(result) {
  const box    = document.getElementById('recognitionResult');
  const name   = document.getElementById('resultName');
  const meta   = document.getElementById('resultMeta');
  const emoji  = document.getElementById('resultEmoji');
  const badges = document.getElementById('resultBadges');

  box.classList.remove('success', 'error', 'warning', 'show');

  if (result.success) {
    box.classList.add('success', 'show');
    emoji.textContent = result.action === 'Check-In' ? '✅' : '🔚';
    name.textContent  = result.employee_name;
    meta.textContent  = `${result.emp_id} · ${result.department} · ${result.time}`;
    badges.innerHTML  = `
      <span class="badge badge-present">${result.action}</span>
      ${result.is_late ? '<span class="badge badge-late">Late Arrival</span>' : ''}
      <span style="font-size:12px;color:var(--text-muted);">Confidence: ${result.confidence}%</span>
    `;
    showToast(result.message, 'success');

    // Flash face frame green
    const frame = document.getElementById('faceFrame');
    frame.style.borderColor = 'var(--teal)';
    frame.style.boxShadow   = '0 0 0 12px rgba(0,230,180,0.3)';
    setTimeout(() => {
      frame.style.borderColor = '';
      frame.style.boxShadow   = '';
    }, 1500);

    // Refresh today's list
    setTimeout(loadTodayAttendance, 600);

  } else if (result.already_marked) {
    box.classList.add('warning', 'show');
    emoji.textContent = '⏱️';
    name.textContent  = result.employee_name || 'Already Marked';
    meta.textContent  = result.message;
    badges.innerHTML  = '<span class="badge badge-late">Duplicate Blocked</span>';

  } else if (result.face_detected) {
    box.classList.add('error', 'show');
    emoji.textContent = '❓';
    name.textContent  = 'Unknown Face';
    meta.textContent  = result.message || 'Face not recognised. Please enroll first.';
    badges.innerHTML  = '<span class="badge badge-absent">Not Enrolled</span>';
  }
  // If no face detected, keep old result visible
}


// ── Today's attendance list ────────────────────────────────

async function loadTodayAttendance() {
  const container = document.getElementById('todayList');
  if (!container) return;

  const today = new Date().toISOString().split('T')[0];

  try {
    const resp = await fetch(`/attendance/?date_from=${today}&date_to=${today}`, {
      headers: { 'X-Requested-With': 'XMLHttpRequest' }
    });
    // Fallback: just fetch the API
    const r2   = await fetch(`/api/dashboard/stats`);
    const data = await r2.json();

    if (data.recent_activity && data.recent_activity.length > 0) {
      container.innerHTML = data.recent_activity.map(rec => `
        <div style="display:flex;align-items:center;gap:10px;padding:8px 0;border-bottom:1px solid var(--border);">
          <div style="width:30px;height:30px;background:var(--teal-dim);border-radius:50%;display:flex;align-items:center;justify-content:center;color:var(--teal);font-weight:700;font-size:12px;flex-shrink:0;">
            ${rec.employee_name ? rec.employee_name[0] : '?'}
          </div>
          <div style="flex:1;min-width:0;">
            <div style="font-size:13px;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${rec.employee_name}</div>
            <div style="font-size:11px;color:var(--text-muted);">${rec.emp_id}</div>
          </div>
          <div style="text-align:right;flex-shrink:0;">
            <div style="font-size:12px;font-weight:600;color:var(--teal);">${rec.check_in}</div>
            ${rec.is_late
              ? '<span class="badge badge-late" style="font-size:9px;">Late</span>'
              : '<span class="badge badge-present" style="font-size:9px;">On Time</span>'}
          </div>
        </div>
      `).join('');
    } else {
      container.innerHTML = '<div style="text-align:center;padding:20px;color:var(--text-muted);font-size:13px;">No check-ins today yet</div>';
    }
  } catch (err) {
    container.innerHTML = '<div style="text-align:center;padding:20px;color:var(--text-muted);font-size:13px;">Could not load records</div>';
  }
}

// Stop camera when page unloads
window.addEventListener('beforeunload', stopCamera);
