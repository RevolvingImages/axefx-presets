# Axe-Fx III presets

Preset pages for the Fractal Audio Axe-Fx III, published with Azure Static Web Apps.
Everything in `site/` is public on the website.

## Add or update a preset

1. Put the HTML file in `site/presets/`.
2. Run `python3 tools/build_index.py` to refresh the home page.
3. Commit and push to `main`. Once Azure is connected, it publishes the change.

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
