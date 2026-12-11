# Final presentation

`final_presentation.pptx` (15 slides, one idea each, about 12 minutes with speaker notes) is built from the
repo's own tables, so every number matches the report.

```bash
cd "Final Project"
python presentation/prepare_data.py          # exports the chart numbers to presentation/data.json
cd presentation
npm install pptxgenjs react react-dom react-icons sharp
node build_deck.js                            # writes final_presentation.pptx
python add_transitions.py final_presentation.pptx   # Morph transitions (Fade fallback)
```

* **Transitions:** Morph on every slide after the title (PowerPoint 2019 / Microsoft 365), with an
  automatic Fade fallback in older versions. Shapes named with a `!!` prefix (the red orb, its icon,
  and the section tag) are matched across slides, so they glide and resize instead of cutting.
* **Live call slide:** uses the latest month-end VIX in the data to predict the following month.
  If the data are refreshed, rerun the three steps above and update the slide 13 speaker notes.
* **Theme colors:** `build_deck.js` applies them with an optional `apply_theme.js` helper; without
  it the deck still builds, using Office's stock palette.
