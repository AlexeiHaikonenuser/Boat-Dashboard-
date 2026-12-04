# Changelog

All notable changes to Boat Dashboard are listed here.

## 1.1.0 — 2026-12-04

### Added

- **Blueprints.** Each boat can have several drawings (for example the hull layout, the engine, or the mast and rigging). You upload a JPG, PNG, WEBP, or PDF (first page), give the drawing a name, and switch between drawings with tabs. A drawing can be renamed, replaced, or deleted.
- Click or tap a drawing to add a numbered point. Each point has a title, a category (Engine, Plumbing, Rigging, Electrical, or Other), a note, a date, and several photos. Markers can be dragged; their positions are stored as a percentage of the image, so they stay in place on a phone or a large screen.
- A list of points sits beside the drawing (under it on a phone), with category filters and a photo count. Photos open in a lightbox and can be deleted.
- Drawings and point photos are stored in `private_uploads/`, outside `static/`, and are only sent to signed-in users who belong to that boat.
- Upgrade script `migrate_blueprints.py` (also run by `migrate_db.py`). It only adds new tables and can be run more than once.
- Interface texts in English, Finnish, Swedish, Russian, and German.

### Upgrade

From the app folder (`boat_dashboard/` in this repository):

```bash
python migrate_blueprints.py
# or: python migrate_db.py
```

Then restart the app. Existing boats, trips, and photos are not changed.

PDF uploads need the optional `poppler-utils` package (`pdftoppm`). Without it, save the page as an image and upload that instead.
