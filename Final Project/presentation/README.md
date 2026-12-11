# Final presentation

`final_presentation.pptx` tells the project as a story in 16 slides, one idea per slide, with
speaker notes (about 12 minutes). Every number comes from the repo's own tables.

```bash
cd "Final Project"
python presentation/prepare_data.py                 # exports the slide numbers to presentation/data.json
cd presentation
npm install pptxgenjs react react-dom react-icons sharp
node build_deck.js                                   # writes final_presentation.pptx and motion.json
python add_motion.py final_presentation.pptx motion.json   # transitions and click animations
```

* **Transitions:** slide 1 fades in; every later slide uses Morph (PowerPoint 2019 / Microsoft 365),
  with an automatic Fade fallback in older versions. Shapes named with a `!!` prefix (the gold orb,
  its icon, the chapter tag, and the in-sample vs. out-of-sample chart) are matched across slides,
  so they glide between positions instead of cutting.
* **Animations:** `build_deck.js` lists each slide's click-by-click builds in `motion.json`
  (fade, wipe from left, wipe from bottom). `[click]` marks in the speaker notes show where to advance.
* **Layouts:** five rotating layouts (white, ivory, navy side panel, navy focus, title/closing) keep
  the viewer's eye moving.
* **Live call slide:** uses the latest month-end VIX in the data. If the data are refreshed, rerun
  the steps above and update the slide 14 speaker notes.
* **Theme colors:** applied by an optional `apply_theme.js` helper; without it the deck still builds.
