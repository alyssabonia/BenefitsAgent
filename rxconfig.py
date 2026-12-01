import os

import reflex as rx
from reflex.plugins.sitemap import SitemapPlugin

# Only watch the code, so saving answers to data/benefits.db doesn't restart the dev server.
os.environ.setdefault("REFLEX_HOT_RELOAD_OVERRIDE_PATHS", "benefits_app:benefits:engine")

config = rx.Config(
    app_name="benefits_app",
    plugins=[rx.plugins.RadixThemesPlugin(theme=rx.theme(appearance="light", has_background=False))],
    disable_plugins=[SitemapPlugin],
)
