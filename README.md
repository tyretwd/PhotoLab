# Optional AI coach (1.1.0)

See [AI_SETUP.md](AI_SETUP.md) for the free-tier setup, access-code configuration, privacy notice, and GitHub/Streamlit upgrade. Standard tools remain independent of Gemini. AI calls occur only when explicitly requested and consented to.

# PhotoLab 1.1.0

**Understand light. Refine color. Make it yours.**

A rule-based photographic darkroom companion for beginners and professionals. JPEG and DNG analysis, guided editing recipes for Darktable and ArtCraft LightCraft, color sampling, scopes and preview controls. No AI API key required.

## Update an existing Streamlit website (no Terminal)

1. Extract `PhotoLab_1.1.0.zip` in Finder. Open your existing GitHub repository (the one already connected to Streamlit). Stay on its deployed branch, normally `main`. Do not rename the repository or change `app.py`'s location.
2. Click **Add file → Upload files**. Drag the nine files `app.py`, `engine.py`, `colorlab.py`, `wheel.py`, `coach.py`, `brand.py`, `requirements.txt`, `launch.command`, and `README.md` from the extracted folder. Upload files directly into the repository root, not the whole folder or the ZIP. Do not upload `.venv`, photos, credentials, or `__pycache__`. Commit with message `Release PhotoLab 1.1.0`. If your branch is protected, create a pull request and merge it.
3. Add the theme file: in the same repo select **Add file → Create new file**, enter `.streamlit/config.toml` as the name, and paste the configuration below. If the file already exists, open it and use the pencil icon to edit it instead. Commit. This step is important for readable dark-themed controls.

```toml
[theme]
base = "dark"
primaryColor = "#9FD8B9"
backgroundColor = "#10151D"
secondaryBackgroundColor = "#18242C"
textColor = "#EDF3EE"
font = "sans serif"

[server]
maxUploadSize = 150

[browser]
gatherUsageStats = false
```

4. Open your existing website. Streamlit watches the deployed GitHub branch and normally updates after commits. No new app is required. If stale, open https://share.streamlit.io, locate the app, open its menu, and select **Reboot**. Use **Manage app** to inspect logs if an error appears. Keep the existing Python version if it worked (3.12 recommended for fresh deployments).
5. If you want a URL without `2`, edit the app's subdomain in Streamlit app settings, if the desired name is available. This changes the public URL; old bookmarks may no longer work. Renaming the displayed product does not require changing the URL.

If the upgrade fails, revert the release commits in GitHub or restore the previous source files from the repository history. Do not delete your Streamlit app.

## Local operation (optional)

Run `bash launch.command` on macOS, or install dependencies and run `python -m streamlit run app.py`. First installation needs internet access. Local operation does not send images to an external host; cloud deployments do process images on the cloud server. No shared cross-session image cache is used; uploads and the active rendered photo remain in the Streamlit session. This is not a guarantee of platform-level privacy. Avoid confidential uploads on a public app.

## The workflow

- **Guided recipe**: select your editor and desired look. Upload a photo. Review potential technical issues, follow the checklist, and adjust only what helps. Each step has a rationale and a stopping criterion. Values are trial settings relative to your existing baseline.
- **Color studio**: sample important colors on a hue wheel, examine palette coverage, and optionally check a known neutral patch. Choose a look for a reason, not merely because a slider is available. Use selective saturation to restrain competing hues. Scopes and tonal balance help advanced users compare before/after.
- **Preview**: adjust sidebar exposure, shadows, highlights, noise, saturation, warmth, tint, contrast, split toning and selected hue. These approximate display-space operations are not a reproduction of either editor's processing pipeline.
- **Diagnostics**: histogram, channel clipping proxy, metadata and candidate region maps. Treat them as measurement aids rather than quality scores.
- **Review & export**: download the editing recipe as text or JSON or save a small preview JPEG. Upload your real edited JPEG for comparison. The original is never rewritten. No XMP or auto-application in desktop editors.

## Technical details and limits

- Python + Streamlit + NumPy + OpenCV + Pillow + rawpy. Analysis is based on heuristics, not a trained semantic model; it cannot determine artistic intent, identify subjects reliably, or diagnose a cast from scenery alone.
- JPEGs are oriented using EXIF and converted from an embedded ICC profile to sRGB when possible. DNG is developed to half-size using camera white balance and resized to at most 1200px for analysis. Large RAW files can still exhaust cloud memory during decoding; use a JPEG export or local mode if necessary. Cloud uploads capped at 150 MB per file by config. Multiple uploads are selectable, one decoded at a time; avoid very large batches.
- The noise proxy is a fine-scale residual on the resized preview, not an ISO-specific measurement. Downsampling can conceal grain. Inspect the original at 100%. Histogram and clipping reflect the rendered preview, not sensor data.
- Darktable and LightCraft settings are suggestions. LightCraft's actual controls depend on installed build; guidance uses its documented Light, Color, Color Mixer and three-way color grading capabilities. Some effects such as denoise may be unavailable. No external editor integration in the website.
- The hue wheel is an original implementation inspired by Darktable Landscapes' Hue Wheel Picker (https://dtcolourwheel.netlify.app/); sample data remains in the embedded component until it is rerun. HSV hue angles differ from editor-native spaces. The visual design takes broad inspiration from ArtCraft (https://getartcraft.com/) but uses an independent PhotoLab identity.

## Verification

Python syntax checks and processing tests were run on a real JPEG and flat gray, black and white synthetic images, with four looks and both editing recipes. Scopes, preview rendering and JSON recipe serialization passed. Streamlit UI, macOS, live cloud deployment and DNG decoding were not exercised in the build environment; verify on the deployed app.
