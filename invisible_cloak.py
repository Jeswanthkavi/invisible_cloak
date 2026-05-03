import cv2
import numpy as np
import time
import threading

class InvisibleCloak:
    def __init__(self):
        self.cap = None
        self.background = None

        # --- HSV range (widened for better detection under varied lighting) ---
        # Lower bound: hue 85, sat 40, val 40 (catches darker/shadowed blues)
        # Upper bound: hue 135, sat 255, val 255 (catches bright blues)
        self.lower_blue = np.array([85, 40, 40])
        self.upper_blue = np.array([135, 255, 255])

        # Morphology kernels
        self.kernel_open  = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        self.kernel_close = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))

        # Temporal smoothing: lightweight running average
        self.prev_mask = None
        self.alpha_temporal = 0.5   # 0.5 = equal weight current/previous (less ghosting)

        # Frame processing
        self.frame_count  = 0
        self.camera_ready = False

        # Background capture runs in a thread so it never blocks streaming
        self._bg_lock    = threading.Lock()
        self._bg_ready   = False
        self._bg_thread  = None

        # Frame reader (keeps latest frame to minimise capture lag)
        self._reader_lock = threading.Lock()
        self._latest_frame = None
        self._reader_thread = None
        self._reader_running = False

        self.open_camera()

    # ------------------------------------------------------------------
    # Camera helpers
    # ------------------------------------------------------------------
    def open_camera(self):
        if self.cap is not None and self.cap.isOpened():
            return

        print("Attempting to open camera...")
        for idx in range(4):
            cap = cv2.VideoCapture(idx)
            if cap.isOpened():
                # Reduce resolution for speed — 640×480 is plenty for this effect
                cap.set(cv2.CAP_PROP_FRAME_WIDTH,  640)
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                cap.set(cv2.CAP_PROP_FPS, 30)
                # Minimise internal buffer so we always get the latest frame
                cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                self.cap = cap
                self.camera_ready = True
                print(f"Camera {idx} opened successfully!")
                # start background frame reader to minimise latency
                self._start_frame_reader()
                return
            cap.release()

        self.camera_ready = False
        print("Error: No webcam found.")

    # ------------------------------------------------------------------
    # Background capture (threaded, non-blocking)
    # ------------------------------------------------------------------
    def _capture_background_worker(self, n_frames=60):
        """Runs in a background thread. Uses running-average instead of
        storing all frames, so memory usage is constant."""
        print("Capturing background (please step aside)…")
        accumulated = None
        count = 0

        for _ in range(n_frames):
            ret, frame = self.cap.read()
            if not ret:
                time.sleep(0.05)
                continue
            frame = cv2.flip(frame, 1)
            frame_f = frame.astype(np.float32)
            accumulated = frame_f if accumulated is None else accumulated * 0.95 + frame_f * 0.05
            count += 1
            time.sleep(0.033)   # ~30 fps pacing

        if count > 0:
            bg = np.clip(accumulated, 0, 255).astype(np.uint8)
            # Mild blur to suppress sensor noise
            bg = cv2.GaussianBlur(bg, (5, 5), 0)
            with self._bg_lock:
                self.background  = bg
                self._bg_ready   = True
            print("Background captured!")
        else:
            print("Background capture failed.")

    def start_background_capture(self):
        if self._bg_thread is not None and self._bg_thread.is_alive():
            return
        self._bg_ready  = False
        self._bg_thread = threading.Thread(
            target=self._capture_background_worker, daemon=True)
        self._bg_thread.start()

    # ------------------------------------------------------------------
    # Frame reader thread (reduces capture-induced lag)
    # ------------------------------------------------------------------
    def _reader_worker(self):
        while self._reader_running and self.cap and self.cap.isOpened():
            ret, frame = self.cap.read()
            if not ret:
                time.sleep(0.005)
                continue
            with self._reader_lock:
                # keep only the latest frame
                self._latest_frame = frame
            # tiny sleep to yield
            time.sleep(0.001)

    def _start_frame_reader(self):
        if self._reader_thread is not None and self._reader_thread.is_alive():
            return
        self._reader_running = True
        self._reader_thread = threading.Thread(target=self._reader_worker, daemon=True)
        self._reader_thread.start()

    def _stop_frame_reader(self):
        self._reader_running = False
        if self._reader_thread is not None:
            self._reader_thread.join(timeout=0.5)
            self._reader_thread = None

    # ------------------------------------------------------------------
    # Contour-based mask filtering to keep only the cloak region
    # ------------------------------------------------------------------
    def _filter_mask_by_contour(self, mask: np.ndarray, min_area: int = 3000) -> np.ndarray:
        contours, _ = cv2.findContours(mask.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            return mask
        kept = np.zeros_like(mask)
        for cnt in contours:
            if cv2.contourArea(cnt) >= min_area:
                cv2.drawContours(kept, [cnt], -1, 255, thickness=cv2.FILLED)
        return kept

    # ------------------------------------------------------------------
    # Mask refinement (lean version — no bilateral filter, no Canny)
    # ------------------------------------------------------------------
    def refine_mask(self, mask: np.ndarray) -> np.ndarray:
        # 1. Remove small noise blobs
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN,  self.kernel_open,  iterations=1)
        # 2. Fill holes inside the cloth region
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, self.kernel_close, iterations=2)

        # 3. Temporal smoothing (blends current with previous mask)
        if self.prev_mask is not None:
            mask = cv2.addWeighted(
                mask.astype(np.float32),           self.alpha_temporal,
                self.prev_mask.astype(np.float32), 1.0 - self.alpha_temporal,
                0
            ).astype(np.uint8)

        self.prev_mask = mask.copy()

        # 4. Soft edge — fast Gaussian blur instead of bilateral
        mask = cv2.GaussianBlur(mask, (7, 7), 0)
        return mask

    # ------------------------------------------------------------------
    # Per-frame processing
    # ------------------------------------------------------------------
    def process_frame(self, frame: np.ndarray) -> np.ndarray:
        frame = cv2.flip(frame, 1)

        with self._bg_lock:
            bg_ready = self._bg_ready
            background = self.background if bg_ready else None

        if background is None:
            # Show raw feed with an overlay while background is still loading
            cv2.putText(frame, "Calibrating… step aside!", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
            return frame

        try:
            hsv  = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            mask = cv2.inRange(hsv, self.lower_blue, self.upper_blue)
            mask = self.refine_mask(mask)
            # Remove small blue objects; keep only the likely cloak region
            mask = self._filter_mask_by_contour(mask, min_area=4000)

            # Build inverse mask
            mask_inv = cv2.bitwise_not(mask)

            # Blend: keep background where cloth is, keep person everywhere else
            # Using addWeighted-style alpha compositing without float division
            alpha  = mask.astype(np.float32) / 255.0          # 1 = invisible region
            alpha3 = alpha[:, :, np.newaxis]                   # broadcast over channels

            result = (frame.astype(np.float32)      * (1.0 - alpha3)
                    + background.astype(np.float32) * alpha3)

            self.frame_count += 1
            return np.clip(result, 0, 255).astype(np.uint8)

        except Exception as e:
            print(f"Frame error: {e}")
            return frame

    # ------------------------------------------------------------------
    # MJPEG generator
    # ------------------------------------------------------------------
    def generate_frames(self):
        if not self.camera_ready:
            self.open_camera()
            if not self.camera_ready:
                yield b''
                return

        # Kick off background capture in parallel
        self.start_background_capture()

        encode_params = [cv2.IMWRITE_JPEG_QUALITY, 80]  # 80 = good quality, fast encode
        retry = 0

        # Use latest frame from reader thread to reduce latency
        while True:
            with self._reader_lock:
                frame = None if self._latest_frame is None else self._latest_frame.copy()

            if frame is None:
                retry += 1
                if retry > 50:
                    print("No frames available from reader thread.")
                    break
                time.sleep(0.01)
                continue

            retry = 0
            processed = self.process_frame(frame)

            ok, buf = cv2.imencode('.jpg', processed, encode_params)
            if not ok:
                continue

            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n'
                   + buf.tobytes()
                   + b'\r\n')

    def release(self):
        # Stop reader thread first
        try:
            self._stop_frame_reader()
        except Exception:
            pass

        if self.cap and self.cap.isOpened():
            self.cap.release()


# ---------------------------------------------------------------------------
# Global instance (reused across requests)
# ---------------------------------------------------------------------------
cloak = InvisibleCloak()

def generate_frames():
    try:
        if not cloak.camera_ready:
            yield b''
            return
        yield from cloak.generate_frames()
    finally:
        pass   # Do NOT release here — the global instance must persist