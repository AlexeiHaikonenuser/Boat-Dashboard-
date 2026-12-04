"""Blueprints: drawings of the boat with numbered points, notes and photos.

Data lives in each boat's own boat_N.db (tables bp_drawings, bp_points, bp_photos).
Files live OUTSIDE static/ (private_uploads/boat_N/blueprints/) so nginx never
serves them directly. They are only sent by blueprint_media() after the
login, boat-selection and boat-membership checks.
"""
import json
import os
import secrets
import shutil
import subprocess
import tempfile
from functools import wraps

from flask import (render_template, request, redirect, url_for, flash, session,
                   jsonify, send_file, abort)
from PIL import Image, ImageOps

from models import get_main_db, get_boat_db
from auth import login_required, boat_required

APP_DIR = os.path.dirname(os.path.abspath(__file__))
PRIVATE_ROOT = os.path.join(APP_DIR, 'private_uploads')

DRAWING_EXTS = {'png', 'jpg', 'jpeg', 'webp', 'pdf'}
PHOTO_EXTS = {'png', 'jpg', 'jpeg', 'webp'}
MAX_FILE_BYTES = 20 * 1024 * 1024        # per file (the app-wide limit is 25 MB per request)
MAX_PIXELS = 60_000_000                   # refuse decompression bombs
DRAWING_MAX_SIDE = 2400
PHOTO_MAX_SIDE = 1600
THUMB_SIDE = 360
MAX_PHOTOS_PER_POINT = 30
CATEGORIES = ['Engine', 'Plumbing', 'Rigging', 'Electrical', 'Other']

Image.MAX_IMAGE_PIXELS = MAX_PIXELS


# ====================== DB ======================
BLUEPRINT_SCHEMA = '''
    CREATE TABLE IF NOT EXISTS bp_drawings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        file_name TEXT NOT NULL,
        width INTEGER,
        height INTEGER,
        sort_order INTEGER DEFAULT 0,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS bp_points (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        drawing_id INTEGER NOT NULL,
        x_pct REAL NOT NULL,
        y_pct REAL NOT NULL,
        title TEXT NOT NULL,
        category TEXT DEFAULT 'Other',
        note TEXT,
        point_date TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(drawing_id) REFERENCES bp_drawings(id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS bp_photos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        point_id INTEGER NOT NULL,
        file_name TEXT NOT NULL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(point_id) REFERENCES bp_points(id) ON DELETE CASCADE
    );

    CREATE INDEX IF NOT EXISTS idx_bp_points_drawing ON bp_points(drawing_id);
    CREATE INDEX IF NOT EXISTS idx_bp_photos_point ON bp_photos(point_id);
'''


def init_blueprint_tables(conn):
    """Only creates the new tables. Never alters or drops existing ones."""
    conn.executescript(BLUEPRINT_SCHEMA)


# ====================== FILES ======================
def _boat_dir(boat_id):
    path = os.path.join(PRIVATE_ROOT, f'boat_{int(boat_id)}', 'blueprints')
    os.makedirs(path, mode=0o750, exist_ok=True)
    return path


def _safe_path(boat_id, file_name):
    """Resolve a stored file name inside the boat folder. Rejects anything odd."""
    if not file_name or '/' in file_name or '\\' in file_name or file_name.startswith('.'):
        return None
    base = os.path.realpath(_boat_dir(boat_id))
    path = os.path.realpath(os.path.join(base, file_name))
    if os.path.dirname(path) != base:
        return None
    return path


def _ext(filename):
    return filename.rsplit('.', 1)[-1].lower() if filename and '.' in filename else ''


def _file_size(file_storage):
    stream = file_storage.stream
    pos = stream.tell()
    stream.seek(0, os.SEEK_END)
    size = stream.tell()
    stream.seek(pos)
    return size


def _pdf_first_page(file_storage):
    """Render page 1 of a PDF to a PIL image with pdftoppm. Returns None if not possible."""
    if not shutil.which('pdftoppm'):
        return None
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, 'in.pdf')
        file_storage.stream.seek(0)
        with open(src, 'wb') as fh:
            shutil.copyfileobj(file_storage.stream, fh)
        with open(src, 'rb') as fh:
            if fh.read(5) != b'%PDF-':
                return None
        try:
            subprocess.run(
                ['pdftoppm', '-f', '1', '-l', '1', '-r', '150', '-png', '-singlefile', src,
                 os.path.join(tmp, 'page')],
                check=True, timeout=60, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            img = Image.open(os.path.join(tmp, 'page.png'))
            img.load()
            return img
        except Exception:
            return None


def _open_image(file_storage, allowed_exts):
    """Validate and decode an upload. Returns (PIL image, error_key)."""
    if not file_storage or not file_storage.filename:
        return None, 'bp_err_no_file'
    ext = _ext(file_storage.filename)
    if ext not in allowed_exts:
        return None, 'bp_err_type'
    if _file_size(file_storage) > MAX_FILE_BYTES:
        return None, 'bp_err_size'
    if ext == 'pdf':
        img = _pdf_first_page(file_storage)
        return (img, None) if img else (None, 'bp_err_pdf')
    try:
        file_storage.stream.seek(0)
        img = Image.open(file_storage.stream)
        if img.format not in ('PNG', 'JPEG', 'WEBP', 'MPO'):
            return None, 'bp_err_type'
        img.load()
        img = ImageOps.exif_transpose(img)
        return img, None
    except Exception:
        return None, 'bp_err_type'


def _store(img, boat_id, max_side, prefer_png=False):
    """Re-encode the picture (drops EXIF/GPS and anything hidden in the file),
    save it with a random name and return (file_name, width, height)."""
    if max(img.size) > max_side:
        img = img.copy()
        img.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
    directory = _boat_dir(boat_id)
    token = secrets.token_hex(16)
    if prefer_png:
        if img.mode not in ('RGB', 'RGBA', 'L', 'LA'):
            img = img.convert('RGBA' if 'A' in img.getbands() else 'RGB')
        name = f'{token}.png'
        img.save(os.path.join(directory, name), 'PNG', optimize=True)
    else:
        if img.mode != 'RGB':
            bg = Image.new('RGB', img.size, (255, 255, 255))
            rgba = img.convert('RGBA')
            bg.paste(rgba, mask=rgba.split()[-1])
            img = bg
        name = f'{token}.jpg'
        img.save(os.path.join(directory, name), 'JPEG', quality=84, optimize=True)
    # small preview for lists and cards
    thumb = img.copy()
    thumb.thumbnail((THUMB_SIDE, THUMB_SIDE), Image.Resampling.LANCZOS)
    if thumb.mode != 'RGB':
        bg = Image.new('RGB', thumb.size, (255, 255, 255))
        rgba = thumb.convert('RGBA')
        bg.paste(rgba, mask=rgba.split()[-1])
        thumb = bg
    thumb.save(os.path.join(directory, f't_{token}.jpg'), 'JPEG', quality=80, optimize=True)
    return name, img.size[0], img.size[1]


def _remove_files(boat_id, file_name):
    for name in (file_name, 't_' + file_name.rsplit('.', 1)[0] + '.jpg'):
        path = _safe_path(boat_id, name)
        if path and os.path.exists(path):
            try:
                os.remove(path)
            except OSError:
                pass


# ====================== ACCESS ======================
def _has_boat_access(boat_id):
    conn = get_main_db()
    row = conn.execute("SELECT 1 FROM boat_users WHERE boat_id=? AND user_id=?",
                       (boat_id, session.get('user_id'))).fetchone()
    conn.close()
    return row is not None


def _csrf_token():
    if 'bp_csrf' not in session:
        session['bp_csrf'] = secrets.token_urlsafe(32)
    return session['bp_csrf']


def _wants_json():
    return request.is_json or request.headers.get('X-Requested-With') == 'fetch'


def blueprint_access(write=False):
    """Same checks as the other boat pages, plus: the user must still belong to the
    boat, writes need the CSRF token, and the demo account can only look."""
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            boat_id = session.get('current_boat_id')
            if not boat_id or not _has_boat_access(boat_id):
                if _wants_json():
                    return jsonify(ok=False, error='forbidden'), 403
                flash('Access denied.', 'danger')
                return redirect(url_for('select_boat'))
            if write:
                if session.get('role') == 'demo':
                    return jsonify(ok=False, error='read_only'), 403
                sent = request.headers.get('X-CSRF-Token') or request.form.get('csrf_token')
                if not sent or not secrets.compare_digest(sent, session.get('bp_csrf', '')):
                    if _wants_json():
                        return jsonify(ok=False, error='csrf'), 400
                    abort(400)
            return f(boat_id, *args, **kwargs)
        return wrapper
    return decorator


# ====================== HELPERS ======================
def _clean_text(value, limit):
    return (value or '').strip()[:limit]


def _clean_pct(value):
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    if v != v:  # NaN
        return None
    return max(0.0, min(100.0, round(v, 3)))


def _clean_date(value):
    value = (value or '').strip()[:10]
    if not value:
        return None
    try:
        from datetime import date
        date.fromisoformat(value)
        return value
    except ValueError:
        return None


def _point_dict(row, photos):
    return {
        'id': row['id'],
        'drawing_id': row['drawing_id'],
        'x': row['x_pct'],
        'y': row['y_pct'],
        'title': row['title'],
        'category': row['category'] if row['category'] in CATEGORIES else 'Other',
        'note': row['note'] or '',
        'date': row['point_date'] or '',
        'photos': [{'id': p['id'],
                    'thumb': url_for('blueprint_media', kind='photo', item_id=p['id'], size='thumb'),
                    'full': url_for('blueprint_media', kind='photo', item_id=p['id'], size='full')}
                   for p in photos],
    }


def _load_point(conn, point_id):
    row = conn.execute("SELECT * FROM bp_points WHERE id=?", (point_id,)).fetchone()
    if not row:
        return None
    photos = conn.execute("SELECT id FROM bp_photos WHERE point_id=? ORDER BY id", (point_id,)).fetchall()
    return _point_dict(row, photos)


def _delete_point(conn, boat_id, point_id):
    for p in conn.execute("SELECT file_name FROM bp_photos WHERE point_id=?", (point_id,)).fetchall():
        _remove_files(boat_id, p['file_name'])
    conn.execute("DELETE FROM bp_photos WHERE point_id=?", (point_id,))
    conn.execute("DELETE FROM bp_points WHERE id=?", (point_id,))


# ====================== ROUTES ======================
def register_blueprint_routes(app):

    @app.route('/blueprints')
    @login_required
    @boat_required
    @blueprint_access()
    def blueprints(boat_id):
        conn = get_boat_db(boat_id)
        init_blueprint_tables(conn)
        drawings = conn.execute(
            "SELECT d.*, (SELECT COUNT(*) FROM bp_points p WHERE p.drawing_id=d.id) AS point_count "
            "FROM bp_drawings d ORDER BY d.sort_order, d.id").fetchall()
        current = None
        wanted = request.args.get('d', type=int)
        for d in drawings:
            if d['id'] == wanted:
                current = d
        if current is None and drawings:
            current = drawings[0]

        points = []
        if current:
            rows = conn.execute("SELECT * FROM bp_points WHERE drawing_id=? ORDER BY id",
                                (current['id'],)).fetchall()
            for r in rows:
                photos = conn.execute("SELECT id FROM bp_photos WHERE point_id=? ORDER BY id",
                                      (r['id'],)).fetchall()
                points.append(_point_dict(r, photos))
        conn.close()

        return render_template(
            'blueprints.html',
            drawings=drawings,
            current=current,
            points=points,
            points_json=json.dumps(points),
            categories=CATEGORIES,
            can_edit=session.get('role') != 'demo',
            csrf_token=_csrf_token(),
        )

    # ---------- drawings ----------
    @app.route('/blueprints/drawings/add', methods=['POST'])
    @login_required
    @boat_required
    @blueprint_access(write=True)
    def blueprint_add_drawing(boat_id):
        lang = session.get('language', 'en')
        from translations import get_text
        name = _clean_text(request.form.get('name'), 60)
        if not name:
            flash(get_text('bp_err_name', lang), 'danger')
            return redirect(url_for('blueprints'))
        img, err = _open_image(request.files.get('file'), DRAWING_EXTS)
        if err:
            flash(get_text(err, lang), 'danger')
            return redirect(url_for('blueprints'))
        file_name, w, h = _store(img, boat_id, DRAWING_MAX_SIDE, prefer_png=True)
        conn = get_boat_db(boat_id)
        init_blueprint_tables(conn)
        order = conn.execute("SELECT COALESCE(MAX(sort_order), 0) + 1 FROM bp_drawings").fetchone()[0]
        cur = conn.execute(
            "INSERT INTO bp_drawings (name, file_name, width, height, sort_order) VALUES (?, ?, ?, ?, ?)",
            (name, file_name, w, h, order))
        conn.commit()
        new_id = cur.lastrowid
        conn.close()
        return redirect(url_for('blueprints', d=new_id))

    @app.route('/blueprints/drawings/<int:drawing_id>/rename', methods=['POST'])
    @login_required
    @boat_required
    @blueprint_access(write=True)
    def blueprint_rename_drawing(boat_id, drawing_id):
        name = _clean_text(request.form.get('name'), 60)
        if name:
            conn = get_boat_db(boat_id)
            conn.execute("UPDATE bp_drawings SET name=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
                         (name, drawing_id))
            conn.commit()
            conn.close()
        return redirect(url_for('blueprints', d=drawing_id))

    @app.route('/blueprints/drawings/<int:drawing_id>/replace', methods=['POST'])
    @login_required
    @boat_required
    @blueprint_access(write=True)
    def blueprint_replace_drawing(boat_id, drawing_id):
        """New picture for the same drawing. Points keep their % positions."""
        lang = session.get('language', 'en')
        from translations import get_text
        conn = get_boat_db(boat_id)
        row = conn.execute("SELECT file_name FROM bp_drawings WHERE id=?", (drawing_id,)).fetchone()
        if not row:
            conn.close()
            abort(404)
        img, err = _open_image(request.files.get('file'), DRAWING_EXTS)
        if err:
            conn.close()
            flash(get_text(err, lang), 'danger')
            return redirect(url_for('blueprints', d=drawing_id))
        file_name, w, h = _store(img, boat_id, DRAWING_MAX_SIDE, prefer_png=True)
        conn.execute("UPDATE bp_drawings SET file_name=?, width=?, height=?, updated_at=CURRENT_TIMESTAMP "
                     "WHERE id=?", (file_name, w, h, drawing_id))
        conn.commit()
        conn.close()
        _remove_files(boat_id, row['file_name'])
        return redirect(url_for('blueprints', d=drawing_id))

    @app.route('/blueprints/drawings/<int:drawing_id>/delete', methods=['POST'])
    @login_required
    @boat_required
    @blueprint_access(write=True)
    def blueprint_delete_drawing(boat_id, drawing_id):
        conn = get_boat_db(boat_id)
        row = conn.execute("SELECT file_name FROM bp_drawings WHERE id=?", (drawing_id,)).fetchone()
        if row:
            for p in conn.execute("SELECT id FROM bp_points WHERE drawing_id=?", (drawing_id,)).fetchall():
                _delete_point(conn, boat_id, p['id'])
            conn.execute("DELETE FROM bp_drawings WHERE id=?", (drawing_id,))
            conn.commit()
            _remove_files(boat_id, row['file_name'])
        conn.close()
        return redirect(url_for('blueprints'))

    # ---------- points (JSON) ----------
    @app.route('/blueprints/points/add', methods=['POST'])
    @login_required
    @boat_required
    @blueprint_access(write=True)
    def blueprint_add_point(boat_id):
        data = request.get_json(silent=True) or {}
        x, y = _clean_pct(data.get('x')), _clean_pct(data.get('y'))
        title = _clean_text(data.get('title'), 120)
        if x is None or y is None or not title:
            return jsonify(ok=False, error='invalid'), 400
        category = data.get('category') if data.get('category') in CATEGORIES else 'Other'
        conn = get_boat_db(boat_id)
        drawing = conn.execute("SELECT id FROM bp_drawings WHERE id=?",
                               (data.get('drawing_id'),)).fetchone()
        if not drawing:
            conn.close()
            return jsonify(ok=False, error='not_found'), 404
        cur = conn.execute(
            "INSERT INTO bp_points (drawing_id, x_pct, y_pct, title, category, note, point_date) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (drawing['id'], x, y, title, category, _clean_text(data.get('note'), 4000),
             _clean_date(data.get('date'))))
        conn.commit()
        point = _load_point(conn, cur.lastrowid)
        conn.close()
        return jsonify(ok=True, point=point)

    @app.route('/blueprints/points/<int:point_id>/update', methods=['POST'])
    @login_required
    @boat_required
    @blueprint_access(write=True)
    def blueprint_update_point(boat_id, point_id):
        data = request.get_json(silent=True) or {}
        conn = get_boat_db(boat_id)
        row = conn.execute("SELECT * FROM bp_points WHERE id=?", (point_id,)).fetchone()
        if not row:
            conn.close()
            return jsonify(ok=False, error='not_found'), 404
        x = _clean_pct(data['x']) if 'x' in data else row['x_pct']
        y = _clean_pct(data['y']) if 'y' in data else row['y_pct']
        title = _clean_text(data['title'], 120) if 'title' in data else row['title']
        if x is None or y is None or not title:
            conn.close()
            return jsonify(ok=False, error='invalid'), 400
        category = row['category']
        if 'category' in data:
            category = data['category'] if data['category'] in CATEGORIES else 'Other'
        note = _clean_text(data['note'], 4000) if 'note' in data else row['note']
        point_date = _clean_date(data['date']) if 'date' in data else row['point_date']
        conn.execute(
            "UPDATE bp_points SET x_pct=?, y_pct=?, title=?, category=?, note=?, point_date=?, "
            "updated_at=CURRENT_TIMESTAMP WHERE id=?",
            (x, y, title, category, note, point_date, point_id))
        conn.commit()
        point = _load_point(conn, point_id)
        conn.close()
        return jsonify(ok=True, point=point)

    @app.route('/blueprints/points/<int:point_id>/delete', methods=['POST'])
    @login_required
    @boat_required
    @blueprint_access(write=True)
    def blueprint_delete_point(boat_id, point_id):
        conn = get_boat_db(boat_id)
        _delete_point(conn, boat_id, point_id)
        conn.commit()
        conn.close()
        return jsonify(ok=True)

    # ---------- photos ----------
    @app.route('/blueprints/points/<int:point_id>/photos', methods=['POST'])
    @login_required
    @boat_required
    @blueprint_access(write=True)
    def blueprint_add_photos(boat_id, point_id):
        conn = get_boat_db(boat_id)
        if not conn.execute("SELECT 1 FROM bp_points WHERE id=?", (point_id,)).fetchone():
            conn.close()
            return jsonify(ok=False, error='not_found'), 404
        have = conn.execute("SELECT COUNT(*) FROM bp_photos WHERE point_id=?", (point_id,)).fetchone()[0]
        errors = []
        for fs in request.files.getlist('photos'):
            if have >= MAX_PHOTOS_PER_POINT:
                errors.append('bp_err_too_many')
                break
            img, err = _open_image(fs, PHOTO_EXTS)
            if err:
                errors.append(err)
                continue
            file_name, _, _ = _store(img, boat_id, PHOTO_MAX_SIDE)
            conn.execute("INSERT INTO bp_photos (point_id, file_name) VALUES (?, ?)", (point_id, file_name))
            have += 1
        conn.execute("UPDATE bp_points SET updated_at=CURRENT_TIMESTAMP WHERE id=?", (point_id,))
        conn.commit()
        point = _load_point(conn, point_id)
        conn.close()
        from translations import get_text
        lang = session.get('language', 'en')
        return jsonify(ok=True, point=point, errors=[get_text(e, lang) for e in sorted(set(errors))])

    @app.route('/blueprints/photos/<int:photo_id>/delete', methods=['POST'])
    @login_required
    @boat_required
    @blueprint_access(write=True)
    def blueprint_delete_photo(boat_id, photo_id):
        conn = get_boat_db(boat_id)
        row = conn.execute("SELECT * FROM bp_photos WHERE id=?", (photo_id,)).fetchone()
        if not row:
            conn.close()
            return jsonify(ok=False, error='not_found'), 404
        conn.execute("DELETE FROM bp_photos WHERE id=?", (photo_id,))
        conn.commit()
        point = _load_point(conn, row['point_id'])
        conn.close()
        _remove_files(boat_id, row['file_name'])
        return jsonify(ok=True, point=point)

    # ---------- private files ----------
    @app.route('/blueprints/media/<kind>/<int:item_id>/<size>')
    @login_required
    @boat_required
    @blueprint_access()
    def blueprint_media(boat_id, kind, item_id, size):
        table = {'drawing': 'bp_drawings', 'photo': 'bp_photos'}.get(kind)
        if not table or size not in ('full', 'thumb'):
            abort(404)
        conn = get_boat_db(boat_id)
        row = conn.execute(f"SELECT file_name FROM {table} WHERE id=?", (item_id,)).fetchone()
        conn.close()
        if not row:
            abort(404)
        name = row['file_name']
        if size == 'thumb':
            name = 't_' + name.rsplit('.', 1)[0] + '.jpg'
        path = _safe_path(boat_id, name)
        if not path or not os.path.exists(path):
            abort(404)
        resp = send_file(path, mimetype='image/png' if name.endswith('.png') else 'image/jpeg',
                         conditional=True, max_age=3600)
        resp.headers['Cache-Control'] = 'private, max-age=3600'
        resp.headers['X-Content-Type-Options'] = 'nosniff'
        return resp
