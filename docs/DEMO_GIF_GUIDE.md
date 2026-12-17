# How to Record a Clean Demo GIF

1. **Set `headless: false` in `config.yaml`** so the Chromium window is visible next to your terminal (or Gradio UI).
2. **Resize windows side-by-side**:
   - Left half: Terminal running `python main.py --task "find the best vegetarian restaurant in Ahmedabad"` (or Gradio UI at `http://localhost:7860`).
   - Right half: Chromium window controlled by Playwright.
3. **Record the screen**:
   - **Linux**: `peek` (`sudo apt install peek`) or `obs-studio` -> export as `.mp4` and convert with `ffmpeg`:
     ```bash
     ffmpeg -i demo.mp4 -vf "fps=12,scale=1200:-1:flags=lanczos" -loop 0 docs/demo.gif
     ```
   - **macOS**: `Cmd + Shift + 5` -> convert `.mov` to `.gif` with `ffmpeg` or `gifski`.
   - **Windows**: `ScreenToGif`.
4. **Keep it short (15–25 seconds)**: Speed up slow page loads 1.5x–2x in `ffmpeg` (`setpts=0.6*PTS`) so recruiters see the full observe -> think -> act -> done loop quickly.
5. **Embed in `README.md`**:
   ```markdown
   ![WebAgent Demo](docs/demo.gif)
   ```
