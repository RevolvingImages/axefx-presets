# Guitars and Axe-Fx III presets

A guitar collection page and preset pages for the Fractal Audio Axe-Fx III, published with Azure Static Web Apps.
Everything in `site/` is public on the website.

## Add or update a preset

1. Put the HTML file in `site/presets/`.
2. Run `python3 tools/build_index.py` to refresh the home page.
3. Commit and push to `main`. Once Azure is connected, it publishes the change.

## Add or update a guitar

Edit the private Guitars spreadsheet. The website follows on its own, usually within an hour or so.

1. A second spreadsheet, the website copy, picks up the public columns and skips guitars marked Sold. Its Website list tab is published as CSV at the address in `data/sheet-url.txt`.
2. The workflow [Update guitars from the spreadsheet](.github/workflows/update-guitars.yml) reads that address every hour, saves `data/guitars.csv`, rebuilds the pages and publishes them. To update right away, open it under Actions and choose **Run workflow**.
3. If the list is empty, broken, or suddenly missing more than 30% of its guitars, the site keeps the last good list and an issue is opened here. If the drop is real, run the workflow with the big change box ticked.

Don't edit `data/guitars.csv` by hand, because the next update replaces it.

### Change a drawing or add a photo

New guitars get a drawing guessed from the model, finish and top wood. To choose it yourself, add a row to `data/looks.csv` with the same brand, model and style:

- `Shape`: superstrat, strat, doublecut, singlecut, semihollow, v, x, explorer or mockingbird.
- `Paint`: a pattern and its colors, such as `burst #ff9a26 #b8140f`.
- `Photo`: a file in `site/guitars/`, shown instead of the drawing, best as a WebP with a transparent background. `Photo Credit`, `Photo Source` and `Photo Note` show under the photo; leave the credit empty for your own photos.

Then run `python3 tools/build_index.py`, commit and push.

## Edit the pickup guide

The words on the pickup page are in `data/pickups.md`. Edit them there; the hourly guitar update rebuilds the page, or run `python3 tools/build_index.py` before you commit.

Which guitars have each pickup comes from the Guitars spreadsheet. When a guitar gets a pickup that isn't in the guide yet, add an entry whose `Match` line is spelled the way the spreadsheet spells it. Until then, the build log lists it.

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
