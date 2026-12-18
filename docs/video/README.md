# Explainer video

A 5:42 video for YouTube, text on screen with no narration: what the converter does, how
to use the desktop app, and what it saves in tokens. The upload text (title, description,
chapters, credits) is in [`youtube.md`](youtube.md). Everything under `build/` is
generated and git-ignored.

## How it is made

1. **Pictures** (the GPU server, from bundles already there): the lecture's 622 frames at one frame
   a second as a grid, the same grid with the 59 kept frames lit, and one still per test
   video.

   ```
   python3 docs/video/grid.py ~/v2md-runs ~/v2md-video/build        # on the GPU server, then copy build/ back
   ```

2. **Demo** (Mac, against the app on the GPU server): [`capture.mjs`](capture.mjs) drives the
   desktop app through its debugging port and records only the page, at 1920x1080, with
   a drawn cursor and captions. The `link` take fetches FuseSchool's "Pressure in
   liquids" (CC BY) on the GPU server; the `file` take uploads the synthetic clip.

   ```
   cd desktop && npx electron . --remote-debugging-port=9333 --disable-backgrounding-occluded-windows
   node docs/video/capture.mjs 9333 docs/video/build/takes out/synthetic.mp4 link file
   ```

   The file slide quotes the demo's own `video.md`: copy it from the link job on the GPU server to
   `build/fuseschool.md`.

3. **Slides** (Mac): [`render.js`](render.js) renders [`slides.html`](slides.html) with
   the desktop app's Electron, reading every number from `bench/results-q2/` (the
   gemma4:e4b runs). It checks each claim written into the slides against those numbers
   and stops if one no longer holds. Each build stays on screen for its reading time.

   ```
   desktop/node_modules/.bin/electron docs/video/render.js
   ```

4. **Video** (the GPU server, where ffmpeg runs): copy `build/slides` and `build/takes` to
   `~/v2md-video/build`, then [`assemble.py`](assemble.py) cross-fades the builds, plays
   the demo's waiting stretch 2.8 times faster (the take says "SPED UP" on screen), and
   writes `video-to-markdown.mp4` and `chapters.txt`.

   ```
   python3 assemble.py ~/v2md-video/build
   ```
