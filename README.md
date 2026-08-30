# Karen Holding — Cinematic Scroll Experience

A scroll-driven frame-animation website built with Flask, GSAP, and an HTML5 Canvas. As the user scrolls, 5 video parts play back frame-by-frame in a seamless, cinematic sequence with a glassmorphism UI overlay.

---

## ✨ Features

- **Frame-by-frame scroll animation** — 600 frames across 5 video parts, driven entirely by scroll position
- **Glassmorphism overlays** — `backdrop-filter: blur()` glass cards for each chapter
- **Seamless chapter transitions** — Parts 1→5 flow without any blank frames or jumps
- **Minimal loading screen** — Clean progress bar, no clutter
- **Chapter indicator dots** — 5-dot navigator in the top-right corner
- **Inter typography** — Modern, clean sans-serif font
- **Dark theme** — Near-black `#050505` background
- **Cover-fit canvas rendering** — Frames always fill the viewport perfectly
- **Responsive** — Re-renders on window resize

---

## 📁 Project Structure

```
3d scroll/
├── app.py                    # Flask application entry point
├── s.py                      # Frame extraction script (OpenCV)
├── templates/
│   └── main.html             # Main HTML — canvas + GSAP animation + glassmorphism UI
├── static/
│   ├── frames/
│   │   ├── part1/            # 120 frames from part1.mp4
│   │   ├── part2/            # 120 frames from part2.mp4
│   │   ├── part3/            # 120 frames from part3.mp4
│   │   ├── part4/            # 120 frames from part4.mp4
│   │   └── part5/            # 120 frames from part5.mp4
│   └── video.mp4             # (legacy sample video)
└── new vid/
    ├── part1.mp4             # Source video — Chapter One
    ├── part2.mp4             # Source video — Chapter Two
    ├── part3.mp4             # Source video — Chapter Three
    ├── part4.mp4             # Source video — Chapter Four
    └── part5.mp4             # Source video — Chapter Five
```

---

## 🚀 Quick Start

### 1. Prerequisites

- Python 3.10+
- pip

### 2. Install dependencies

```bash
pip install flask opencv-python
```

### 3. Extract frames (only needed once)

If the `static/frames/partX/` folders are empty or missing, run the extraction script:

```bash
python s.py
```

> This extracts every 2nd frame from each video part into its own folder.  
> Output: **600 frames total** (120 per part × 5 parts).

### 4. Run the server

```bash
python app.py
```

Open your browser at **[http://127.0.0.1:5000](http://127.0.0.1:5000)**

---

## 🎬 How It Works

| Layer | Technology | Role |
|-------|-----------|------|
| Backend | Flask (Python) | Serves HTML template and static frame images |
| Animation | GSAP + ScrollTrigger | Maps scroll progress → frame index |
| Rendering | HTML5 Canvas | Draws each frame with cover-fit scaling |
| UI | CSS glassmorphism | Blur overlay cards for chapter text |
| Font | Google Fonts — Inter | Clean, modern typography |

**Scroll mapping:**
- Total scroll height: `2500vh` (500vh per part)
- Frame 0–119 → Part 1 (scroll 0–20%)
- Frame 120–239 → Part 2 (scroll 20–40%)
- Frame 240–359 → Part 3 (scroll 40–60%)
- Frame 360–479 → Part 4 (scroll 60–80%)
- Frame 480–599 → Part 5 (scroll 80–100%)

---

## 🖼️ Chapter Overlays

Each chapter has a glassmorphism text overlay that fades in and out during its scroll range:

| Chapter | Position | Animation |
|---------|----------|-----------|
| One — *The Beginning of Everything* | Center | Fade up |
| Two — *Form Follows Feeling* | Bottom left | Slide from left |
| Three — *Less Noise. More Signal.* | Center | Scale in |
| Four — *Built to Last* | Bottom right | Slide from right |
| Five — *The Future Is Now* | Center | Fade up |

---

## ⚙️ Configuration

To change the number of frames per part, update this constant in `templates/main.html`:

```js
const FRAMES_PER_PART = 120;  // adjust if you re-extract at a different rate
const TOTAL_PARTS = 5;
```

To change scroll speed (scrub smoothness), adjust:

```js
scrub: 1.2   // higher = more lag/smoothness
```

---

## 📦 Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| Flask | ≥ 2.0 | Web server |
| opencv-python | ≥ 4.0 | Frame extraction from video |
| GSAP (CDN) | 3.12.2 | Scroll animation |
| ScrollTrigger (CDN) | 3.12.2 | Scroll → timeline mapping |
| Google Fonts — Inter (CDN) | — | Typography |

---

## 📝 License

MIT — free to use and modify.
