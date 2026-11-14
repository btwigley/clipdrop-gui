# Clipdrop GUI

A desktop GUI application for the [Clipdrop (Stability AI)](https://clipdrop.co/) API. Provides batch image processing with two main workflows:

- **Uncrop / Extend** — Expand images to wallpaper dimensions (e.g., 3840x2160) with AI-generated fill
- **Remove Background** — Batch remove backgrounds from multiple images at once

Built with PySide6 for a native desktop experience on Windows, macOS, and Linux.

## Features

- Drag-and-drop file loading
- Batch processing with progress tracking
- Multiple output resolution presets (1080p, 1440p, 4K, custom)
- Source-image thumbnails with a per-image status (the result is saved to the output folder)
- Configurable output directory; an existing file is never overwritten (a name already taken gets `-2`, `-3`, ...)
- Requests are spaced about 1.1 seconds apart; a throttled (HTTP 429) or failed image is reported and the batch moves on (it is not retried automatically)
- A network, API or file error on one image is reported for that image and never stops the batch from finishing

## Tests

```bash
pip install -r requirements.txt pytest
python -m pytest tests -q
```

The tests run the batch workers with a stubbed API: no key, network or window is needed.

## Setup

1. Get a Clipdrop API key from [clipdrop.co/apis](https://clipdrop.co/apis)

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Create a `.env` file (or copy the example):

```bash
cp .env.example .env
```

4. Add your API key to `.env`:

```
CLIPDROP_API_KEY=your_actual_key_here
```

5. Run:

```bash
python main.py
```

## Requirements

- Python 3.10+
- A Clipdrop API key (paid — see their pricing at clipdrop.co)

## License

MIT — see [LICENSE](LICENSE).

---

Built by [Wigley Studios](https://wigleystudios.com)
