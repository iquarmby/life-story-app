// Browser-only adapter. Keep the native bytes until discard or successful upload.
class LocalRecorder {
  constructor() {
    this.stream = null;
    this.generation = 0;
  }

  async start() {
    if (this.stream) throw Error('Busy');
    const generation = ++this.generation;
    const type = 'audio/webm;codecs=opus';
    if (!MediaRecorder.isTypeSupported(type)) throw Error('Unsupported format');
    const stream = await navigator.mediaDevices.getUserMedia({audio: true});
    if (generation !== this.generation) {
      stream.getTracks().forEach(t => t.stop());
      throw Error('Cancelled');
    }
    this.stream = stream;
    try {
      const recorder = new MediaRecorder(stream, {mimeType: type});
      const chunks = [];
      this.recorder = recorder;
      this.finished = new Promise(resolve => {
        recorder.ondataavailable = e => chunks.push(e.data);
        recorder.onerror = () => { this.release(); resolve(null); };
        recorder.onstop = () => {
          this.release();
          resolve(new Blob(chunks, {type}));
        };
      });
      recorder.start();
      this.clearPreview();
    } catch (error) {
      this.release();
      throw error;
    }
  }

  release() {
    this.stream?.getTracks().forEach(t => t.stop());
    this.stream = null;
  }

  async stop() {
    const generation = this.generation;
    if (this.recorder.state !== 'inactive') this.recorder.stop();
    const blob = await this.finished;
    if (!blob?.size || generation !== this.generation) throw Error('Empty');
    this.url = URL.createObjectURL(blob);
    this.audio = new Audio(this.url);
    return new Uint8Array(await blob.arrayBuffer());
  }

  preview(bytes) {
    this.clearPreview();
    this.url = URL.createObjectURL(new Blob([bytes], {type: bytes[0] === 82 ? "audio/wav" : "audio/webm"}));
    this.audio = new Audio(this.url);
    return this.play();
  }

  play() {
    this.audio.currentTime = 0;
    return this.audio.play();
  }

  clearPreview() {
    this.audio?.pause();
    if (this.url) URL.revokeObjectURL(this.url);
    this.url = this.audio = null;
  }

  dispose() {
    ++this.generation;
    if (this.recorder?.state === 'recording') this.recorder.stop();
    this.release();
    this.clearPreview();
  }
}
window.LocalRecorder = LocalRecorder;

