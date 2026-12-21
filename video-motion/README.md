# Astra concept-film motion pipeline

This is an **unofficial concept film**, not an OpenAI production. The project uses a local production workflow rather than GPT-6.3 Astra or third-party agents: Node.js composes and animates the SVG frames, `sharp` rasterizes them, FFmpeg encodes picture, and Python/NumPy creates and mixes the ambient bed with the selected narration.

## Render

From the repository root (Python 3.11+, Node 22+, FFmpeg via `imageio-ffmpeg`):

```bash
python3 -m venv .venv
.venv/bin/pip install numpy imageio-ffmpeg
cd video-motion && npm ci && cd ..
node video-motion/render.mjs --draft
node video-motion/render.mjs --final
```

The final 23-second 1920×1080 H.264/AAC film is written to `artifacts/GPT-6.3_Astra_launch_film.mp4`.

## Production passes / skill checklist

- **Creative direction:** one promise, six short beats, one model story.
- **Fact review:** align model capability statements to the official release; no unsourced benchmark figures.
- **Motion / design:** custom SVG-built frames, kinetic type, parallax push-in, linked workflow diagrams, moving keyframes, waveform, restrained palette, and short dissolves.
- **Sound:** selected voiceover, original low-level ambient score, vocal compression, limiter, and fade.
- **QA:** verify the 23-second runtime, 16:9 1080p resolution, H.264/AAC playback, chapter/voice timing, UI labels, and disclaimer.

The interface is explicitly marked illustrative. OpenAI's logo and proprietary typeface are not used. The end card says that the concept is unofficial.

## Factual basis

- [GPT-6.3 Astra announcement](https://openai.com/index/introducing-gpt-6-3-astra/) — codebase conventions, direct motion/audio understanding, and persistent mode, including work that may continue for hours or more than a day.
- [OpenAI brand guidelines](https://openai.com/brand/) — whitespace, geometric point motif, and restrained monochrome/blue visual treatment; used only as high-level visual reference.

The narration WAV in `assets/` is a generated creative asset. No Astra API key, Astra model endpoint, or separate agent was connected or invoked in this environment.
