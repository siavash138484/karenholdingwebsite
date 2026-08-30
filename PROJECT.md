# Project: 3D Scroll-Driven 5-Part Video Animation Website

## Architecture
A high-performance, scroll-driven interactive 3D web experience served by Flask. The user scrolls through a 2500vh container pinned by GSAP ScrollTrigger, driving high-fidelity frame-by-frame canvas animation smoothly across 5 sequential video parts (600 frames total). Glassmorphism overlay cards fade in and out with cinematic choreography, providing structured narrative information for each part.

### Key Architectural Layers
1. **Extraction Layer (`extract_frames.py`)**:
   - Uses OpenCV 5.0.0 (`cv2.VideoCapture`) with `ThreadPoolExecutor(max_workers=5)`.
   - Extracts every 2nd frame from `new vid/part1.mp4` through `part5.mp4`.
   - Outputs exactly 120 sequentially named JPEGs (`frame_0001.jpg` to `frame_0120.jpg`) per part into `static/frames/part1/` through `part5/` at JPEG quality 85.
2. **Backend Server Layer (`app.py`)**:
   - Flask WSGI application with custom `@app.after_request` headers adding `Cache-Control: public, max-age=31536000, immutable` for `/static/frames/`.
   - Dynamic filesystem scanner `get_frames_manifest()` scanning `static/frames/part1..5`.
   - Endpoints:
     - `GET /`: Renders `templates/main.html` with injected manifest data.
     - `GET /api/manifest`: JSON manifest returning frame counts, paths, and total frames.
     - `GET /api/health`: Health check endpoint verifying presence of all 5 parts with $\ge 10$ frames.
3. **Frontend Canvas Engine (`templates/main.html`)**:
   - HTML5 Canvas with High-DPI (Retina) DPR scaling (capped at 2.0) and dynamic `object-fit: cover` aspect ratio math.
   - Monotonic continuous global frame mapper ($0 \le F \le 599$) mapped across 5 parts ($120$ frames each) with zero-jump boundary transitions.
   - Frame retention rendering (`lastRenderedImg`) to prevent black flashes during fast scrub.
   - 2-Tier progressive image preloader (Tier 1: 25 initial frames + poster frames for $<800\text{ms}$ TTI; Tier 2: 6-way concurrent background streaming).
4. **Glassmorphism UI System (`templates/main.html`)**:
   - Dark theme background (`#050505`).
   - Frosted glassmorphism cards (`backdrop-filter: blur(18px) saturate(190%)`, `rgba(18, 18, 22, 0.65)`, `border: 1px solid rgba(255, 255, 255, 0.12)`).
   - Google Font 'Inter' typography.
   - 5 distinct narrative overlays with headline and subline, choreographed via GSAP ScrollTrigger timeline to fade in, hold, and fade out cleanly across parts 1 through 5.
   - Minimal loading screen with smooth progress bar that fades away completely upon initial buffer readiness.
   - Zero debug boxes or leftover development artifacts.

---

## Feature Inventory
| # | Feature | Description | Milestone | Source |
|---|---------|-------------|-----------|--------|
| F1 | Video Asset Extraction | Python script extracting every 2nd frame from 5 MP4 videos into `static/frames/part1`..`part5` as `frame_0001.jpg`..`frame_0120.jpg` | M1 | ORIGINAL_REQUEST §R1 |
| F2 | Extraction Concurrency & Quality | ThreadPool extraction completing in $<5$s with JPEG Q=85 | M1 | Survey Explorer 1 |
| F3 | Dynamic Manifest & Health API | Flask `/api/manifest` and `/api/health` providing dynamic frame counts & health checks | M2 | Survey Explorer 2 |
| F4 | Static Asset Cache Optimization | `Cache-Control: public, max-age=31536000, immutable` for `/static/frames/` | M2 | Survey Explorer 2 |
| F5 | Flask Page Serving | Route `/` rendering `templates/main.html` | M2 | ORIGINAL_REQUEST §R4 |
| F6 | High-DPI Responsive Canvas | 2x DPR-scaled HTML5 canvas with subpixel `object-fit: cover` rendering on resize | M3 | ORIGINAL_REQUEST §R2 |
| F7 | GSAP ScrollTrigger 2500vh Pinning | Pinned scroll container spanning 2500vh (500vh per part) with smooth scrub inertia | M3 | ORIGINAL_REQUEST §R2 |
| F8 | Monotonic 5-Part Frame Mapping | Unified frame progression ($0 \le F \le 599$) across all 5 parts with zero-jump boundaries | M3 | ORIGINAL_REQUEST §R2 |
| F9 | Progressive Preloading Engine | 2-Tier preloader: Fast interactive buffer + 6-stream background caching with fallback retention | M3 | Survey Explorer 3 |
| F10 | Glassmorphism Dark UI Styling | `#050505` dark background, `backdrop-filter: blur(18px)`, obsidian card styling, Inter font | M4 | ORIGINAL_REQUEST §R3 |
| F11 | 5-Part Narrative Overlays | 5 distinct headline/subline cards with GSAP fade in/out timeline choreography | M4 | ORIGINAL_REQUEST §R3 |
| F12 | Clean UI & Minimal Loading Screen | Minimal on-brand dark loading indicator that dismisses cleanly; zero debug artifacts | M4 | ORIGINAL_REQUEST §R3 |
| F13 | E2E Integration & Verification | 100% pass of Tiers 1-4 E2E Test Suite and Tier 5 Adversarial Hardening | M5 | Acceptance Criteria |

---

## Milestones
| # | Name | Scope | Dependencies | Status |
|---|------|-------|-------------|--------|
| M1 | Frame Extraction Engine | Implement `extract_frames.py` and extract all 600 frames into `static/frames/part1`..`part5` | none | IN_PROGRESS |
| M2 | Flask Server & Static Serving | Update `app.py` with immutable caching, `/api/manifest`, `/api/health`, and `/` route | M1 | PLANNED |
| M3 | Canvas Scroll Engine & GSAP Timeline | Implement canvas DPR scaling, `object-fit: cover`, monotonic multi-part mapping, progressive preloader | M2 | PLANNED |
| M4 | Glassmorphism UI & Overlay System | Implement frosted obsidian glass cards, 5 narrative overlays, GSAP fade choreography, minimal loader, clean UI | M3 | PLANNED |
| M5 | E2E Testing Pass & Hardening | Execute full E2E Test Suite (Tiers 1-4) to 100% pass, run Tier 5 Adversarial Hardening | M4, TEST_READY | PLANNED |

---

## Interface Contracts

### M1 ↔ M2 / Frontend (Filesystem Asset Contract)
- Frame directories: `static/frames/part1/`, `static/frames/part2/`, `static/frames/part3/`, `static/frames/part4/`, `static/frames/part5/`
- Frame file pattern: `frame_%04d.jpg` starting from `frame_0001.jpg` up to `frame_0120.jpg`
- Total frames: 120 per part, 600 total.

### M2 ↔ Frontend (API & Server Contract)
- `GET /api/manifest` -> `{"parts": [{"part": 1, "count": 120, "path": "/static/frames/part1/"}, ...], "total_frames": 600, "status": "ok"}`
- `GET /api/health` -> `{"status": "healthy", "parts_count": 5, "total_frames": 600}` (200 OK)
- `GET /static/frames/part{N}/frame_{XXXX}.jpg` -> Returns JPEG with `Cache-Control: public, max-age=31536000, immutable`
- `GET /` -> Returns HTML with `main.html`

### M3 ↔ M4 (Frontend Data & Component Contract)
- Canvas element: `<canvas id="hero-canvas"></canvas>` inside `<div id="canvas-container">`
- Scroll wrapper: `<div id="scroll-wrapper" style="height: 2500vh;">`
- Overlay container: `<div id="overlay-container">` containing `.glass-card#card-1` through `.glass-card#card-5`
- Loading element: `<div id="loader">` with `<div class="loader-progress">`

---

## Code Layout
- `extract_frames.py`: Python script for extracting frames from `new vid/*.mp4` to `static/frames/part*`.
- `app.py`: Flask server application with caching, manifest, health check, and route `/`.
- `templates/main.html`: Complete single-page template containing HTML5 canvas, glassmorphism UI, GSAP + ScrollTrigger scripts, preloader, and styling.
- `static/frames/`: Extracted JPEG frames structured by part folder (`part1/` to `part5/`).
- `tests/`: Comprehensive E2E test scripts (`test_e2e_suite.py`, `test_tiers.py`, etc.).
