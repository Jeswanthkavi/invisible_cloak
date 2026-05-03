**Invisible Cloak — Full Code Explanation**

- **Files:** [invisible_cloak.py](invisible_cloak.py), [color_calibration.py](color_calibration.py)

**Overview:**
- **Purpose:** Explain how the project implements a simple "invisibility cloak" effect using background substitution and color masking. The effect detects a cloth of a chosen color (blue in the shipped config), then replaces pixels of that cloth with a previously-captured background image, producing an "invisible" region.

**High-level Flow:**
- **Startup:** Create an `InvisibleCloak` instance (global `cloak`) which opens the camera and starts a frame reader thread.
- **Background capture:** The background is captured in a separate thread by `start_background_capture()` / `_capture_background_worker()` while the user steps out of frame.
- **Per-frame processing:** New frames are read (via a low-latency reader thread), processed by `process_frame()` to produce composited frames where the detected cloth area is replaced with the background.
- **Output:** `generate_frames()` yields MJPEG multipart frames (suitable for streaming to a browser or web client).

**File: [invisible_cloak.py](invisible_cloak.py)**

- **Key class:** `InvisibleCloak`
  - `__init__(self)`:
    - Initializes camera state, HSV color range (`lower_blue`, `upper_blue`), morphology kernels, temporal smoothing parameters (`prev_mask`, `alpha_temporal`), threading locks and background/frame-reader threads.
    - Calls `open_camera()` which tries camera indices 0..3 and configures capture resolution, FPS, and buffer size.

  - Camera helpers:
    - `open_camera()` — opens a webcam, sets resolution to 640×480, FPS to 30, and reduces internal buffer for lower latency; starts the frame reader thread.

  - Background capture:
    - `_capture_background_worker(self, n_frames=60)` — runs in a daemon thread to capture `n_frames` frames while the user steps aside. Uses an exponential running-average accumulation (accumulated = accumulated * 0.95 + frame * 0.05) to avoid storing all frames and reduce memory usage. Produces a mildly blurred background and stores it under `self.background` protected by `self._bg_lock` and marks `_bg_ready`.
    - `start_background_capture()` — triggers the worker thread if not already running.

  - Frame reader thread (low latency):
    - `_reader_worker()` keeps continuously reading from `cap.read()` and stores only the latest frame in `self._latest_frame` (protected by `self._reader_lock`). This minimizes delay due to camera buffering.
    - `_start_frame_reader()` / `_stop_frame_reader()` manage that reader thread.

  - Mask creation and refinement:
    - `process_frame(frame)`:
      - Flips frame horizontally (`cv2.flip(frame, 1)`). If background is not ready, overlays a calibration message and returns raw feed.
      - Converts the frame to HSV and thresholds with `cv2.inRange(hsv, self.lower_blue, self.upper_blue)` to detect the configured blue range.
      - Calls `refine_mask()` to apply morphological open/close, temporal smoothing blending with previous mask (`self.prev_mask`), and a Gaussian blur for soft edges.
      - Calls `_filter_mask_by_contour(mask, min_area=4000)` to remove small detections and keep the main cloak contour(s) only. This reduces false positives from small blue objects.
      - Builds an alpha mask (`alpha = mask / 255.0`) and composites: result = frame*(1-alpha) + background*alpha, returning a uint8 image.

    - `refine_mask(mask)`:
      - Applies `cv2.morphologyEx` with `MORPH_OPEN` (small kernel) to remove noise and `MORPH_CLOSE` (larger kernel) to fill holes.
      - Temporal smoothing: blends current mask with `self.prev_mask` using `self.alpha_temporal` to reduce flicker/ghosting.
      - Soft edges: a Gaussian blur on mask to create smoother alpha transitions.

    - `_filter_mask_by_contour(mask, min_area=3000)`:
      - Finds contours and draws only those whose area >= `min_area` into a cleaned mask. This discards small stray detections.

  - Output generator:
    - `generate_frames()` yields JPEG frames in an MJPEG multipart format. It ensures the camera is ready, triggers background capture, pulls the most recent frame from the reader thread, processes it, encodes to JPEG, and yields bytes for streaming.

  - Cleanup:
    - `release()` stops the reader thread and releases the capture device.

  - Global instance and wrapper:
    - `cloak = InvisibleCloak()` — global, reused across requests.
    - `generate_frames()` (module-level) yields from `cloak.generate_frames()`; intentionally does not release the global instance so subsequent calls can reuse the camera and background.

**Important Parameters & Where to Tune:**
- **HSV ranges:** `lower_blue` and `upper_blue` in `__init__` — change these to match your cloth color or tune with the calibration tool in `color_calibration.py`.
- **Morphology kernels:** `kernel_open` (5×5) and `kernel_close` (15×15) — increase `open` size to remove more small noise; increase `close` to close larger holes.
- **Min contour area:** in `_filter_mask_by_contour` / `process_frame` (`min_area=4000`) — increase to ignore smaller blue objects.
- **Temporal smoothing:** `alpha_temporal` (default 0.5) — higher values weight current mask more (less ghosting from previous mask), lower values smooth more but could lag moving edges.
- **Background capture frames:** `_capture_background_worker(n_frames=60)` — capturing more frames yields a more stable background but takes longer.

**Performance considerations:**
- Resolution is limited to 640×480 for a balance between quality and CPU load.
- A separate reader thread and a background capture thread reduce UI lag and blocking.
- JPEG quality is set to 80 in `generate_frames()` for faster encoding.

**File: [color_calibration.py](color_calibration.py)**

- **Purpose:** A small interactive utility to help pick robust HSV lower/upper bounds for the cloth color. It shows a live camera feed, lets you draw a rectangle over the cloth, and computes robust HSV ranges using percentiles.

- **How it works:**
  - Opens camera at 640×480.
  - Lets the user draw a rectangle via mouse drag (mouse callbacks). The selected region is extracted as `roi` once the user presses SPACE.
  - Converts `roi` to HSV and computes 5th and 95th percentiles on each HSV channel to ignore outliers, then applies margins (`-8` to `+8` for H and `-30`/+30 for S/V) to produce `h_min, s_min, v_min` and `h_max, s_max, v_max`.
  - Prints Python lines you can copy into `invisible_cloak.py` to set `lower_blue` and `upper_blue`.

- **Key implementation details:**
  - Uses percentiles rather than raw min/max to be robust to specular highlights or shadows inside the selection.
  - Shows the center pixel's live HSV value as guidance for manual tuning.
  - Keyboard controls: `SPACE` = capture, `r` = reset selection, `q` = quit.

**How to run and calibrate:**
- Run `color_calibration.py` standalone to pick color ranges:

  - Put the cloth roughly centered, draw a rectangle around a typical area (avoid edges and specular highlights), press SPACE.
  - Copy the printed `lower_blue` / `upper_blue` arrays into `invisible_cloak.py` (replace the values in the `__init__`).

- Start the invisibility effect:
  - Example usage (if using as script or Flask stream): ensure the program imports and starts `cloak = InvisibleCloak()` and calls `generate_frames()` to obtain JPEG frame bytes.
  - Step aside while the background capture prints "Capturing background (please step aside)…" and completes.

**Troubleshooting & Tips:**
- False positives (other blue objects detected):
  - Increase `min_area` or narrow HSV range.
  - Use a cloth with a saturated, non-textured surface.
- Flickering/ghosting around edges:
  - Adjust `alpha_temporal` (higher reduces ghosting but may lag edges), or smaller Gaussian blur in `refine_mask`.
- Background capture poor quality (ghosted person still visible):
  - Ensure you step fully out of the frame and remain still while background capture runs.
  - Increase `n_frames` in `_capture_background_worker`.
- Low performance / slow frame rate:
  - Lower resolution, reduce kernel sizes, or use hardware acceleration for OpenCV if available.

**Key symbols to know:**
- `InvisibleCloak` — main class implementing the effect.
- `process_frame()` — processes a single frame and returns composited result.
- `generate_frames()` — yields MJPEG frame bytes for streaming.
- `start_background_capture()` — triggers background acquisition; you must capture background without the subject in frame.

**Suggestions for improvements:**
- Replace simple HSV thresholding with a learned segmentation model for more robust cloth detection under varied lighting.
- Use GPU-accelerated OpenCV or smaller neural segmentation model for higher resolutions.
- Add UI controls or web endpoints to trigger background capture and to show current HSV thresholds live.

---

Document created at `docs/invisible_cloak_and_color_calibration_explanation.md`. If you'd like, I can:
- Commit this file to git, or
- Insert the calibrated HSV values into `invisible_cloak.py` for you, or
- Add live UI controls to trigger background capture.
