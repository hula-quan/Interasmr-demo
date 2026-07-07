# InterASMR Demo Page

Static demo page inspired by [DeepASMR samples](https://vivian556123.github.io/deepasmr-demo/).

**Paper link format:** `https://<your-username>.github.io/interasmr-demo/`

This folder is a **self-contained static website** — no Python server is needed in production.  
`python3 -m http.server` is only for local preview during development.

## What gets published

Everything under `demo/` that the browser needs:

```
demo/
  index.html              # main page
  data/samples.json       # sample metadata
  assets/
    figures/*.svg         # taxonomy figures
    frames/*.jpg          # keyframes
    audio/**/*.mp3        # reference + model audio (~30 MB)
  .nojekyll               # required for GitHub Pages
```

Do **not** use `--skip-audio` before publishing (it leaves `.wav` paths that are gitignored and may not play).

## One-time: prepare assets

On a machine with access to internal audio paths:

```bash
cd demo
python3 scripts/prepare_demo_assets.py   # needs ffmpeg; converts to MP3
```

## Local preview (development only)

```bash
cd demo
python3 -m http.server 8080
# open http://localhost:8080
```

Stop the server when done — it is not a deployment.

## Deploy to GitHub Pages (recommended for paper)

Same pattern as [deepasmr-demo](https://github.com/vivian556123/deepasmr-demo).

### Option A — dedicated demo repo (simplest URL)

1. Create a new public repo, e.g. `interasmr-demo`.
2. Copy **only** the contents of this `demo/` folder to the repo root (not the whole InterASMR codebase).
3. Commit and push:

   ```bash
   cd demo
   git init
   git add index.html data assets .nojekyll README.md
   git commit -m "Add InterASMR project demo page"
   git branch -M main
   git remote add origin git@github.com:<username>/interasmr-demo.git
   git push -u origin main
   ```

4. GitHub → **Settings → Pages** → Source: **Deploy from branch** → Branch: `main` / `/ (root)`.
5. Wait ~1–2 minutes. Site: `https://<username>.github.io/interasmr-demo/`
6. Put that URL in the paper (e.g. footnote or project page).

### Option B — demo inside the main InterASMR repo

1. Push the full repo including `demo/assets/` (MP3s are not gitignored; only `*.wav` is).
2. Pages → Source: branch `main`, folder **`/demo`**.
3. URL: `https://<username>.github.io/InterASMR/demo/`

Relative paths in `index.html` work for both layouts.

### Option C — zip + lab server

```bash
cd demo && zip -r ../interasmr-demo.zip index.html data assets .nojekyll
```

Upload the zip to any static host (nginx, Apache, object storage + CDN). Unzip so `index.html` is at the site root.

## Checklist before linking in the paper

- [ ] Ran `prepare_demo_assets.py` **without** `--skip-audio`
- [ ] Opened the deployed URL in an incognito window (not localhost)
- [ ] Overview audio plays; SVO-AQA tables load; no console errors
- [ ] Total size ≈ 30–35 MB (fine for GitHub Pages)

## Asset sources (for regenerating)

| Asset | Source |
|-------|--------|
| Keyframes | `/exp/ziyi.yang/youtube_asmr/figs/` |
| Reference + model audio | `/exp/leying.zhang/2026-asmr-nonspeech/model_infer/asmr_v3/` |
| SVO-AQA prompts | `youtube_asmr/InterASMR_hf/SVO-AQA/test_subset/bank.json` |
| Inference captions | `youtube_asmr/infer_test/data/infer_test_gt.json` |

Edit sample IDs in `scripts/prepare_demo_assets.py`, then re-run the prepare script.
