/* NEXCODE v0.1 — WebRTC Camera Scanner & Multi-Segment Frame Queue */

window.NexCamera = (() => {
  let stream = null;
  let capturedBlobs = new Map(); // tile_index -> Blob
  let activeCodeId = null;
  let expectedTotal = 0;

  function resetQueue() {
    capturedBlobs = new Map();
    activeCodeId = null;
    expectedTotal = 0;
  }

  async function start(videoEl) {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      throw new Error(
        "Camera API unavailable in this browser context. Use HTTPS or localhost, or upload a saved NEXCODE image."
      );
    }
    stop(videoEl);
    stream = await navigator.mediaDevices.getUserMedia({
      video: {
        facingMode: { ideal: "environment" },
        width: { ideal: 1280 },
        height: { ideal: 960 },
      },
      audio: false,
    });
    videoEl.srcObject = stream;
    await videoEl.play();
  }

  function stop(videoEl) {
    if (stream) {
      stream.getTracks().forEach((t) => t.stop());
      stream = null;
    }
    if (videoEl) {
      videoEl.srcObject = null;
    }
  }

  function captureCanvasBlob(videoEl, canvasEl) {
    return new Promise((resolve, reject) => {
      const vw = videoEl.videoWidth;
      const vh = videoEl.videoHeight;
      if (!vw || !vh) {
        reject(new Error("Camera video stream not ready yet."));
        return;
      }
      canvasEl.width = vw;
      canvasEl.height = vh;
      const ctx = canvasEl.getContext("2d");
      ctx.drawImage(videoEl, 0, 0, vw, vh);
      canvasEl.toBlob((blob) => {
        if (!blob) reject(new Error("Failed to capture frame from camera."));
        else resolve(blob);
      }, "image/png");
    });
  }

  async function captureAndQueue(videoEl, canvasEl) {
    const blob = await captureCanvasBlob(videoEl, canvasEl);
    const meta = await window.NexAPI.scanSingleFrame(blob);

    if (activeCodeId && activeCodeId !== meta.code_id) {
      throw new Error(
        `Scanned segment belongs to ${meta.code_id}, different from active code ${activeCodeId}. Clear queue to switch.`
      );
    }
    activeCodeId = meta.code_id;
    expectedTotal = meta.total_tiles;
    capturedBlobs.set(meta.tile_index, blob);

    return {
      meta,
      codeId: activeCodeId,
      received: Array.from(capturedBlobs.keys()).sort((a, b) => a - b),
      total: expectedTotal,
      complete: capturedBlobs.size === expectedTotal,
    };
  }

  function getQueuedBlobs() {
    return Array.from(capturedBlobs.entries())
      .sort((a, b) => a[0] - b[0])
      .map(([idx, blob]) => new File([blob], `cam_tile_${idx + 1}.png`, { type: "image/png" }));
  }

  return {
    start,
    stop,
    captureAndQueue,
    getQueuedBlobs,
    resetQueue,
    isRunning: () => Boolean(stream),
    queueSize: () => capturedBlobs.size,
  };
})();
