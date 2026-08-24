/**
 * audio-recorder.js
 * ==================
 * Two small, dependency-free helpers used by app.js:
 *
 *  - AudioRecorder: wraps the MediaRecorder API to capture microphone audio
 *    as a Blob (used for speech-to-text upload).
 *  - SignalVisualizer: renders the "live signal" bar visualization (the
 *    dashboard's signature element) driven by a Web Audio AnalyserNode.
 *
 * No audio is ever written to disk in the browser - recordings live in
 * memory only for the duration of one request.
 */

class AudioRecorder {
  constructor() {
    this.mediaRecorder = null;
    this.chunks = [];
    this.stream = null;
  }

  get isSupported() {
    return !!(navigator.mediaDevices && window.MediaRecorder);
  }

  async requestStream() {
    if (!this.isSupported) {
      throw new Error("This browser does not support microphone recording.");
    }
    this.stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    return this.stream;
  }

  async start() {
    const stream = await this.requestStream();
    this.chunks = [];
    const mimeType = MediaRecorder.isTypeSupported("audio/webm")
      ? "audio/webm"
      : "";
    this.mediaRecorder = mimeType
      ? new MediaRecorder(stream, { mimeType })
      : new MediaRecorder(stream);

    this.mediaRecorder.addEventListener("dataavailable", (event) => {
      if (event.data && event.data.size > 0) {
        this.chunks.push(event.data);
      }
    });

    this.mediaRecorder.start();
    return stream;
  }

  stop() {
    return new Promise((resolve, reject) => {
      if (!this.mediaRecorder) {
        reject(new Error("Recording was never started."));
        return;
      }
      this.mediaRecorder.addEventListener(
        "stop",
        () => {
          const blob = new Blob(this.chunks, {
            type: this.mediaRecorder.mimeType || "audio/webm",
          });
          this._releaseStream();
          resolve(blob);
        },
        { once: true },
      );
      this.mediaRecorder.stop();
    });
  }

  _releaseStream() {
    if (this.stream) {
      this.stream.getTracks().forEach((track) => track.stop());
      this.stream = null;
    }
  }
}

class SignalVisualizer {
  /**
   * @param {HTMLElement} container - element to fill with bar spans
   * @param {number} barCount - how many bars to render
   */
  constructor(container, barCount = 28) {
    this.container = container;
    this.barCount = barCount;
    this.bars = [];
    this.audioContext = null;
    this.analyser = null;
    this.source = null;
    this.rafId = null;
    this._buildBars();
  }

  _buildBars() {
    this.container.innerHTML = "";
    for (let i = 0; i < this.barCount; i += 1) {
      const bar = document.createElement("span");
      this.container.appendChild(bar);
      this.bars.push(bar);
    }
  }

  /** Attach to a live MediaStream (microphone) and start animating. */
  attachStream(stream) {
    this.audioContext = new (
      window.AudioContext || window.webkitAudioContext
    )();
    this.analyser = this.audioContext.createAnalyser();
    this.analyser.fftSize = 64;
    this.source = this.audioContext.createMediaStreamSource(stream);
    this.source.connect(this.analyser);
    this.container.classList.add("active");
    this._loop();
  }

  /** Idle "breathing" animation used while the assistant is speaking/thinking. */
  startAmbient(mode = "assistant") {
    this.container.classList.toggle("assistant-active", mode === "assistant");
    this.container.classList.toggle("active", mode === "user");
    let t = 0;
    const step = () => {
      t += 0.12;
      this.bars.forEach((bar, i) => {
        const wave = Math.sin(t + i * 0.4) * 0.5 + 0.5;
        bar.style.height = `${8 + wave * 28}px`;
      });
      this.rafId = requestAnimationFrame(step);
    };
    this._cancelLoop();
    step();
  }

  _loop() {
    const data = new Uint8Array(this.analyser.frequencyBinCount);
    const render = () => {
      this.analyser.getByteFrequencyData(data);
      const step = Math.floor(data.length / this.barCount) || 1;
      this.bars.forEach((bar, i) => {
        const value = data[i * step] || 0;
        const height = 8 + (value / 255) * 72;
        bar.style.height = `${height}px`;
      });
      this.rafId = requestAnimationFrame(render);
    };
    render();
  }

  _cancelLoop() {
    if (this.rafId) {
      cancelAnimationFrame(this.rafId);
      this.rafId = null;
    }
  }

  stop() {
    this._cancelLoop();
    this.container.classList.remove("active", "assistant-active");
    this.bars.forEach((bar) => {
      bar.style.height = "8px";
    });
    if (this.source) {
      this.source.disconnect();
      this.source = null;
    }
    if (this.audioContext) {
      this.audioContext.close().catch(() => {});
      this.audioContext = null;
    }
  }
}
