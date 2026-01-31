import reflex as rx

config = rx.Config(
    app_name="onlyVans",
    plugins=[
        rx.plugins.SitemapPlugin(),
        rx.plugins.TailwindV4Plugin(),
    ]
)