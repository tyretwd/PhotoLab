# PhotoLab 2 — local photo editing coach

## Upgrade an existing PhotoLab installation (Mac)
Stop the old server in Terminal using Control+C. Extract the ZIP in Downloads. In Terminal:

```bash
cd ~/Downloads/PhotoLab_v2
cp app.py engine.py colorlab.py wheel.py requirements.txt launch.command README.md ~/Downloads/PhotoLab/
cd ~/Downloads/PhotoLab
bash launch.command
```

This overwrites only the listed application source files, keeping the original virtual environment. If desired, back up those files before copying. If your folder names differ, adjust the paths. Open http://127.0.0.1:8501 manually. Keep Terminal running. No new Python dependencies are required for v1 users. The headless launcher avoids the first-run email prompt and checks existing imports before attempting installation. For a separate fresh installation, simply run `bash launch.command` in the v2 folder; first-time dependency installation requires internet.

## Workflow
1. Upload JPEG/DNG. Choose Darktable or generic Lightcraft workflow and style.
2. Editing guide gives Apply / Check / Optional steps and verification checks. Sidebar adjustments update the preview and instructions; not native editor-exact values.
3. Color lab: analyze hue coverage and tonal color, try selective saturation or split toning, inspect RGB/luma waveform and HSV-based vectorscope. The neutral sampler only works on a known neutral object; use its position sliders to choose a patch. Its correction units are preview-only.
4. Hue wheel: choose original/preview; click meaningful regions; compare angles and saturation; change radius or weighting for new samples; undo/clear; export PNG or CSV. Save before changing other controls because Streamlit reruns may reset the component. Samples are independent of the Python editing controls.
5. Review & export: export text/JSON instructions, preview JPEG, or compare an edited JPEG. Open a working copy in Darktable if installed.

## References
- Darktable Landscapes, Hue Wheel Picker: https://dtcolourwheel.netlify.app/ — inspiration for click-to-sample wheel, multiple markers, sample radius and export. Independently implemented in wheel.py, no external assets or network calls.
- Darktable 5.8 color balance RGB: https://docs.darktable.org/usermanual/5.8/en/module-reference/processing-modules/color-balance-rgb/
- Darktable 5.8 color equalizer: https://docs.darktable.org/usermanual/5.8/en/module-reference/processing-modules/color-equalizer/

## Limitations
Offline heuristic computer vision, not a learned vision model. Rendered preview resized to 1800px; the hue picker downsizes further to 1100x800. DNG requires RawPy; not every camera RAW file is supported. Preview is not Darktable's actual scene-referred rendering, and display HSV angles differ from Darktable's hue space. No direct XMP import. Color dominance does not imply error. Lightcraft product/version not confirmed; generic controls only. No photos sent to any service. Browser component runs local JavaScript; exported sample CSV and wheel are separate from the main recipe. PNG/CSV download depends on browser iframe download support. Tested Python analysis with original river JPEG and synthetic cases, not full browser UI or macOS/DNG in this environment.
