# Guitars and Axe-Fx III presets

A guitar collection page and preset pages for the Fractal Audio Axe-Fx III, published with Azure Static Web Apps.
Everything in `site/` is public on the website.

## Add or update a preset

1. Put the HTML file in `site/presets/`.
2. Run `python3 tools/build_index.py` to refresh the home page.
3. Commit and push to `main`. Once Azure is connected, it publishes the change.

## Add or update a guitar

1. Edit `data/guitars.csv`, one row per guitar. This file is public, so leave out where guitars are kept, what they cost and serial numbers.
2. `Shape` picks the body outline: superstrat, strat, doublecut, singlecut, semihollow, v, x, explorer or mockingbird. `Paint` is a pattern and its colors, such as `burst #ff9a26 #b8140f`.
3. To show a photo instead of the drawing, put it in `site/guitars/` and fill in `Photo` (the file name), `Photo Credit`, `Photo Source` and `Photo Note`.
4. Run `python3 tools/build_index.py`, then commit and push.

## Connect Azure (once)

In the [Azure portal](https://portal.azure.com), choose **Create a resource**, then **Static Web Apps**, then **Create**.

| Setting | Value |
|---|---|
| Plan type | Free |
| Source | GitHub |
| Repository / Branch | `axefx-presets` / `main` |
| Build presets | Custom |
| App location | `/site` |
| Api location | leave empty |
| Output location | leave empty |

Azure adds its own deployment workflow to this repository and publishes the site.
The address is on the resource's Overview page.
