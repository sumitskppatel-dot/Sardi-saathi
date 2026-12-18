"""
Sardi Saathi — kambal aur garam kapdon ke donation ka platform.

Sardi me ek taraf log khule me sote hain, dusri taraf gharon me extra
kambal aur garam kapde pade rehte hain. Sardi Saathi dono ko jodta hai:
donor apna kambal/kapda list karta hai aur pickup time chun leta hai,
volunteer use collect karke zarooratmand tak pahuncha deta hai.

Chalane ke liye:
    pip install -r requirements.txt
    python app.py
Phir browser me http://127.0.0.1:5000 kholo.
"""

import os
import sqlite3
from datetime import datetime, timedelta
from functools import wraps

from flask import (
    Flask,
    abort,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.utils import secure_filename

from i18n import (
    CONDITION_KEYS,
    DEFAULT_LANGUAGE,
    ITEM_KEYS,
    LANGUAGES,
    LANGUAGE_CODES,
    SLOT_KEYS,
    STATUS_KEYS,
    item_search_words,
    translate,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "sardi_saathi.db")
UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
ALLOWED_PHOTO_EXT = {"png", "jpg", "jpeg", "webp", "gif"}

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY") or os.urandom(32)
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024  # photo zyada se zyada 5 MB
app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(days=30)

# Admin login (README me nahi likha hai — sirf site chalane wale ke liye)
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")

ITEM_TYPES = [
    "Kambal (Blanket)",
    "Sweater",
    "Shawl",
    "Jacket",
    "Garam Kapde",
    "Joote (Shoes)",
    "Moze (Socks)",
    "Dastane (Gloves)",
]

# Har cheez ki taiyaar tasveer (static/img me). Donor apni photo na lagaye
# to card par yahi dikhti hai; donor ki photo ho to wahi sabse upar rehti hai.
ITEM_IMAGES = {
    "Kambal (Blanket)": "img/kambal-1.jpg",
    "Sweater": "img/sweater-1.jpg",
    "Shawl": "img/shawl-1.jpg",
    "Jacket": "img/jacket-1.jpg",
    "Garam Kapde": "img/garam-kapde-1.jpg",
    "Joote (Shoes)": "img/joote-1.jpg",
    "Moze (Socks)": "img/moze-1.jpg",
    "Dastane (Gloves)": "img/dastane-1.jpg",
}
CONDITIONS = ["Naya", "Achha", "Thoda Purana"]
SLOTS = [
    "Jitni jaldi ho sake",
    "Subah 8-10",
    "Dopahar 12-2",
    "Shaam 4-6",
    "Raat 7-9",
]
STATUSES = ["pending", "collected", "delivered"]

# Chuni hui bhasha is cookie me yaad rehti hai (1 saal).
LANG_COOKIE = "lang"


# --------------------------------------------------------------------------
# Database
# --------------------------------------------------------------------------

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = sqlite3.connect(DATABASE)
    db.row_factory = sqlite3.Row
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS donations (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            donor_name  TEXT NOT NULL,
            mobile      TEXT NOT NULL,
            item_type   TEXT NOT NULL,
            size        TEXT,
            condition   TEXT NOT NULL,
            quantity    INTEGER NOT NULL DEFAULT 1,
            area        TEXT NOT NULL,
            address     TEXT,
            slot        TEXT NOT NULL,
            photo       TEXT,
            status      TEXT NOT NULL DEFAULT 'pending',
            created_at  TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS needs (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT NOT NULL,
            item_needed  TEXT NOT NULL,
            quantity     INTEGER NOT NULL DEFAULT 1,
            area         TEXT NOT NULL,
            mobile       TEXT NOT NULL,
            created_at   TEXT NOT NULL
        );
        """
    )
    db.commit()

    # Pehli baar chalane par kuch donations aur zarooratein pehle se daal do,
    # taaki page khaali na lage. Sirf tab jab table bilkul khaali ho.
    count = db.execute("SELECT COUNT(*) AS c FROM donations").fetchone()["c"]
    if count == 0:
        seed_data(db)
    db.close()


def seed_data(db):
    now = datetime.now()

    def days_ago(n, hour=11):
        return (now - timedelta(days=n)).replace(
            hour=hour, minute=15, second=0, microsecond=0
        ).strftime("%Y-%m-%d %H:%M:%S")

    donations = [
        # donor, mobile, item, size, condition, qty, area, address, slot, status, din pehle, photo
        ("Sunita Devi", "9826012345", "Kambal (Blanket)", "Double", "Achha", 2,
         "Awadhpuri, Bhopal", "Awadhpuri, near Shiv Mandir", "Shaam 4-6", "delivered", 9, "img/kambal-1.jpg"),
        ("Amit Kumar", "9425018765", "Sweater", "L", "Achha", 3,
         "TT Nagar, Bhopal", "TT Nagar, Mata Mandir ke paas", "Subah 8-10", "delivered", 8, "img/sweater-1.jpg"),
        ("Priya Sharma", "9893012456", "Shawl", "Badi", "Naya", 2,
         "Kolar Road, Bhopal", "Kolar Road, Chunabhatti", "Dopahar 12-2", "delivered", 7, "img/shawl-1.jpg"),
        ("Rakesh Patel", "9425178890", "Kambal (Blanket)", "Single", "Thoda Purana", 4,
         "Karra, Satna", "Karra, Rewa Road, Shiv Mandir ke paas", "Jitni jaldi ho sake", "delivered", 6, "img/kambal-2.jpg"),
        ("Kavita Singh", "9752013344", "Jacket", "M", "Achha", 2,
         "Hoshangabad Road, Bhopal", "Hoshangabad Road, Misrod", "Shaam 4-6", "collected", 3, "img/jacket-1.jpg"),
        ("Mohd. Imran", "9827056677", "Garam Kapde", "Mix", "Achha", 5,
         "Jahangirabad, Bhopal", "Jahangirabad, bus stand ke paas", "Raat 7-9", "collected", 2, "img/garam-kapde-1.jpg"),
        ("Neha Verma", "9406512233", "Kambal (Blanket)", "Double", "Naya", 1,
         "Arera Colony, Bhopal", "Arera Colony, E-7", "Subah 8-10", "pending", 1, "img/kambal-1.jpg"),
        ("Sanjay Yadav", "9424934455", "Sweater", "XL", "Thoda Purana", 2,
         "Maihar, Satna", "Maihar, station road", "Dopahar 12-2", "pending", 1, "img/sweater-2.jpg"),
        ("Pooja Mishra", "9893567788", "Shawl", "Chhoti", "Achha", 3,
         "Satna", "Satna, Civil Lines", "Shaam 4-6", "pending", 0, "img/shawl-2.jpg"),
        ("Vikash Gupta", "9826099900", "Jacket", "L", "Naya", 1,
         "MP Nagar, Bhopal", "MP Nagar Zone-2", "Jitni jaldi ho sake", "pending", 0, "img/jacket-2.jpg"),
        ("Ramesh Chandra", "9425371122", "Joote (Shoes)", "UK 8", "Achha", 2,
         "Bairagarh, Bhopal", "Bairagarh, main market ke paas", "Shaam 4-6", "pending", 0, "img/joote-1.jpg"),
        ("Anita Kushwaha", "9752183344", "Moze (Socks)", "Free Size", "Naya", 6,
         "Karra, Satna", "Karra, Rewa Road", "Subah 8-10", "delivered", 2, "img/moze-1.jpg"),
        ("Deepak Soni", "9893456677", "Dastane (Gloves)", "M", "Achha", 3,
         "Awadhpuri, Bhopal", "Awadhpuri, Hujur", "Dopahar 12-2", "collected", 1, "img/dastane-1.jpg"),
        ("Farhan Khan", "9826127788", "Joote (Shoes)", "UK 9", "Thoda Purana", 1,
         "Satna", "Satna, station ke saamne", "Raat 7-9", "pending", 0, "img/joote-2.jpg"),
    ]
    for d in donations:
        db.execute(
            """INSERT INTO donations
               (donor_name, mobile, item_type, size, condition, quantity,
                area, address, slot, photo, status, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (d[0], d[1], d[2], d[3], d[4], d[5], d[6], d[7], d[8], d[11], d[9], days_ago(d[10])),
        )

    needs = [
        ("Seva Samiti, Bhopal", "Kambal (Blanket)", 25, "Bhopal Railway Station ke aas-paas", "9826011122", 5),
        ("Apna Ghar Ashram", "Sweater aur Shawl", 15, "Kolar Road, Bhopal", "9425022233", 4),
        ("Rahat Foundation", "Garam Kapde", 40, "Satna bus stand ke paas", "9893033344", 2),
        ("Kamla Devi", "Kambal (Blanket)", 2, "Karra, Satna", "9752044455", 1),
    ]
    for n in needs:
        db.execute(
            """INSERT INTO needs (name, item_needed, quantity, area, mobile, created_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (n[0], n[1], n[2], n[3], n[4], days_ago(n[5])),
        )
    db.commit()


# --------------------------------------------------------------------------
# Chhoti madad (helpers)
# --------------------------------------------------------------------------

def clean_mobile(raw):
    digits = "".join(ch for ch in (raw or "") if ch.isdigit())
    if digits.startswith("91") and len(digits) == 12:
        digits = digits[2:]
    return digits


def photo_ok(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_PHOTO_EXT


def save_photo(file_storage):
    """Photo save karo aur static ke hisaab se raasta do (uploads/<naam>).
    Photo na ho to None, galat type ho to False."""
    if not file_storage or not file_storage.filename:
        return None
    if not photo_ok(file_storage.filename):
        return False  # galat type ki file
    name = secure_filename(file_storage.filename)
    stamp = datetime.now().strftime("%Y%m%d%H%M%S%f")
    final_name = f"{stamp}_{name}"
    # AWS S3 (optional): S3_BUCKET set ho to photo bucket me jaati hai.
    # S3_ENDPOINT_URL dene par wahi code LocalStack par bhi chalta hai,
    # bina AWS account ke. Bucket na ho ya upload fail ho to photo
    # local static/uploads me save hoti hai — donate kabhi rukta nahi.
    bucket = os.environ.get("S3_BUCKET")
    if bucket:
        try:
            import boto3

            endpoint = os.environ.get("S3_ENDPOINT_URL") or None
            client = boto3.client("s3", endpoint_url=endpoint)
            key = "uploads/" + final_name
            client.upload_fileobj(
                file_storage,
                bucket,
                key,
                ExtraArgs={"ContentType": file_storage.mimetype or "image/jpeg"},
            )
            if endpoint:
                return f"{endpoint.rstrip('/')}/{bucket}/{key}"
            region = os.environ.get("AWS_REGION", "ap-south-1")
            return f"https://{bucket}.s3.{region}.amazonaws.com/{key}"
        except Exception:
            file_storage.seek(0)
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    file_storage.save(os.path.join(UPLOAD_FOLDER, final_name))
    return "uploads/" + final_name


def counters(db):
    row = db.execute(
        """SELECT
               COUNT(*) AS total,
               SUM(CASE WHEN status = 'pending'   THEN 1 ELSE 0 END) AS pending,
               SUM(CASE WHEN status = 'collected' THEN 1 ELSE 0 END) AS collected,
               SUM(CASE WHEN status = 'delivered' THEN 1 ELSE 0 END) AS delivered,
               COALESCE(SUM(CASE WHEN status = 'delivered' THEN quantity ELSE 0 END), 0) AS delivered_qty
           FROM donations"""
    ).fetchone()
    return {
        "total": row["total"] or 0,
        "pending": row["pending"] or 0,
        "collected": row["collected"] or 0,
        "delivered": row["delivered"] or 0,
        "delivered_qty": row["delivered_qty"] or 0,
    }


def current_language():
    """Cookie se chuni hui bhasha; na ho ya galat ho to Hinglish."""
    lang = request.cookies.get(LANG_COOKIE, "")
    return lang if lang in LANGUAGE_CODES else DEFAULT_LANGUAGE


def tr(key, **values):
    """Is request ki bhasha me text (flash / error messages ke liye)."""
    return translate(current_language(), key, **values)


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("admin_login"))
        return view(*args, **kwargs)

    return wrapped


@app.context_processor
def inject_common():
    lang = current_language()

    def t(key, **values):
        return translate(lang, key, **values)

    def label_of(keys, value):
        # Database ki asal value ka dikhne wala naam is bhasha me;
        # pehchan na ho to value jaisi hai waisi dikha do.
        key = keys.get(value)
        return t(key) if key else value

    html_lang = next(html for code, _name, html in LANGUAGES if code == lang)
    return {
        "t": t,
        "lang": lang,
        "html_lang": html_lang,
        "languages": LANGUAGES,
        # Pehli baar (cookie na ho) home page par bhasha chunne ka box.
        "show_lang_chooser": (
            request.endpoint == "home"
            and request.cookies.get(LANG_COOKIE) not in LANGUAGE_CODES
        ),
        "status_labels": {s: t(STATUS_KEYS[s]) for s in STATUSES},
        "item_label": lambda value: label_of(ITEM_KEYS, value),
        "condition_label": lambda value: label_of(CONDITION_KEYS, value),
        "slot_label": lambda value: label_of(SLOT_KEYS, value),
        "item_images": ITEM_IMAGES,
    }


# --------------------------------------------------------------------------
# Pages
# --------------------------------------------------------------------------

@app.route("/language")
def set_language():
    """Header/chooser se bhasha chuno, cookie me yaad rakho, wahi page
    nayi bhasha me dobara kholo."""
    code = request.args.get("code", "")
    if code not in LANGUAGE_CODES:
        code = DEFAULT_LANGUAGE
    next_page = request.args.get("next", "/")
    # Sirf apni site ke page par wapas bhejo, bahar ki link par nahi.
    if not next_page.startswith("/") or next_page.startswith("//"):
        next_page = "/"
    response = redirect(next_page)
    response.set_cookie(
        LANG_COOKIE, code, max_age=365 * 24 * 60 * 60, samesite="Lax"
    )
    return response


@app.route("/")
def home():
    db = get_db()
    recent = db.execute(
        "SELECT * FROM donations ORDER BY id DESC LIMIT 6"
    ).fetchall()
    needs_preview = db.execute(
        "SELECT * FROM needs ORDER BY id DESC LIMIT 3"
    ).fetchall()
    return render_template(
        "home.html",
        counts=counters(db),
        recent=recent,
        needs_preview=needs_preview,
        item_types=ITEM_TYPES,
    )


@app.route("/donate", methods=["GET", "POST"])
def donate():
    if request.method == "POST":
        form = request.form
        donor_name = form.get("donor_name", "").strip()
        mobile = clean_mobile(form.get("mobile", ""))
        item_type = form.get("item_type", "").strip()
        size = form.get("size", "").strip()
        condition = form.get("condition", "").strip()
        area = form.get("area", "").strip()
        address = form.get("address", "").strip()
        slot = form.get("slot", "").strip()
        try:
            quantity = int(form.get("quantity", "1"))
        except ValueError:
            quantity = 0

        error = None
        if not donor_name:
            error = tr("err_name")
        elif len(mobile) != 10:
            error = tr("err_mobile")
        elif item_type not in ITEM_TYPES:
            error = tr("err_item")
        elif condition not in CONDITIONS:
            error = tr("err_condition")
        elif quantity < 1 or quantity > 500:
            error = tr("err_qty")
        elif not area:
            error = tr("err_area")
        elif slot not in SLOTS:
            error = tr("err_slot")

        photo_name = None
        if not error:
            photo_name = save_photo(request.files.get("photo"))
            if photo_name is False:
                error = tr("err_photo_type")

        if error:
            flash(error, "error")
            return render_template(
                "donate.html",
                item_types=ITEM_TYPES,
                conditions=CONDITIONS,
                slots=SLOTS,
                form=form,
            )

        db = get_db()
        cur = db.execute(
            """INSERT INTO donations
               (donor_name, mobile, item_type, size, condition, quantity,
                area, address, slot, photo, status, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?)""",
            (
                donor_name, mobile, item_type, size, condition, quantity,
                area, address, slot, photo_name,
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            ),
        )
        db.commit()
        return redirect(url_for("donate_success", donation_id=cur.lastrowid))

    return render_template(
        "donate.html",
        item_types=ITEM_TYPES,
        conditions=CONDITIONS,
        slots=SLOTS,
        form={},
    )


@app.route("/donate/success/<int:donation_id>")
def donate_success(donation_id):
    db = get_db()
    donation = db.execute(
        "SELECT * FROM donations WHERE id = ?", (donation_id,)
    ).fetchone()
    if donation is None:
        abort(404)
    return render_template("donate_success.html", d=donation)


@app.route("/donations")
def donations():
    status = request.args.get("status", "").strip()
    item = request.args.get("item", "").strip()
    q = request.args.get("q", "").strip()
    if status not in STATUSES:
        status = ""
    if item not in ITEM_TYPES:
        item = ""

    # Jo filter chuna hai, wahi lagega — status, cheez aur khoj teeno saath chal sakte hain.
    clauses, params = [], []
    if status:
        clauses.append("status = ?")
        params.append(status)
    if item:
        clauses.append("item_type = ?")
        params.append(item)
    if q:
        like = f"%{q}%"
        # Cheez ka naam kisi bhi bhasha me likha ho (कंबल / কম্বল /
        # blanket / kambal) to us cheez ke donations bhi khoj me aayein.
        matched_items = [
            db_value
            for db_value, names in item_search_words().items()
            if any(q.lower() in name for name in names)
        ]
        search_clause = "(item_type LIKE ? OR area LIKE ? OR donor_name LIKE ?"
        params.extend([like, like, like])
        if matched_items:
            search_clause += " OR item_type IN (%s)" % ",".join(
                "?" for _ in matched_items
            )
            params.extend(matched_items)
        clauses.append(search_clause + ")")

    sql = "SELECT * FROM donations"
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    sql += " ORDER BY id DESC"

    db = get_db()
    rows = db.execute(sql, params).fetchall()
    return render_template(
        "donations.html",
        donations=rows,
        active_status=status,
        active_item=item,
        q=q,
        counts=counters(db),
    )


@app.route("/needs", methods=["GET", "POST"])
def needs():
    db = get_db()
    if request.method == "POST":
        form = request.form
        name = form.get("name", "").strip()
        item_needed = form.get("item_needed", "").strip()
        area = form.get("area", "").strip()
        mobile = clean_mobile(form.get("mobile", ""))
        try:
            quantity = int(form.get("quantity", "1"))
        except ValueError:
            quantity = 0

        error = None
        if not name:
            error = tr("err_need_name")
        elif not item_needed:
            error = tr("err_need_item")
        elif quantity < 1 or quantity > 10000:
            error = tr("err_need_qty")
        elif not area:
            error = tr("err_need_area")
        elif len(mobile) != 10:
            error = tr("err_mobile")

        if error:
            flash(error, "error")
        else:
            db.execute(
                """INSERT INTO needs (name, item_needed, quantity, area, mobile, created_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (
                    name, item_needed, quantity, area, mobile,
                    datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                ),
            )
            db.commit()
            flash(tr("flash_need_added"), "success")
            return redirect(url_for("needs"))

    rows = db.execute("SELECT * FROM needs ORDER BY id DESC").fetchall()
    return render_template("needs.html", needs=rows, form=request.form)


@app.route("/volunteer")
def volunteer():
    db = get_db()
    pending = db.execute(
        "SELECT * FROM donations WHERE status = 'pending' ORDER BY id ASC"
    ).fetchall()
    collected = db.execute(
        "SELECT * FROM donations WHERE status = 'collected' ORDER BY id ASC"
    ).fetchall()
    delivered = db.execute(
        "SELECT * FROM donations WHERE status = 'delivered' ORDER BY id DESC LIMIT 10"
    ).fetchall()
    return render_template(
        "volunteer.html",
        pending=pending,
        collected=collected,
        delivered=delivered,
        counts=counters(db),
    )


@app.route("/volunteer/<int:donation_id>/collect", methods=["POST"])
def volunteer_collect(donation_id):
    db = get_db()
    db.execute(
        "UPDATE donations SET status = 'collected' WHERE id = ? AND status = 'pending'",
        (donation_id,),
    )
    db.commit()
    flash(tr("flash_collected"), "success")
    return redirect(url_for("volunteer"))


@app.route("/volunteer/<int:donation_id>/deliver", methods=["POST"])
def volunteer_deliver(donation_id):
    db = get_db()
    db.execute(
        "UPDATE donations SET status = 'delivered' WHERE id = ? AND status = 'collected'",
        (donation_id,),
    )
    db.commit()
    flash(tr("flash_delivered"), "success")
    return redirect(url_for("volunteer"))


# --------------------------------------------------------------------------
# Admin
# --------------------------------------------------------------------------

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if session.get("admin"):
        return redirect(url_for("admin"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if ADMIN_PASSWORD and username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session["admin"] = True
            session.permanent = True
            return redirect(url_for("admin"))
        flash(tr("flash_login_error"), "error")
    return render_template("admin_login.html")


@app.route("/admin/logout")
def admin_logout():
    session.pop("admin", None)
    flash(tr("flash_logout"), "success")
    return redirect(url_for("home"))


@app.route("/admin")
@admin_required
def admin():
    db = get_db()
    all_donations = db.execute(
        "SELECT * FROM donations ORDER BY id DESC"
    ).fetchall()
    all_needs = db.execute("SELECT * FROM needs ORDER BY id DESC").fetchall()
    return render_template(
        "admin.html",
        counts=counters(db),
        donations=all_donations,
        needs=all_needs,
        statuses=STATUSES,
    )


@app.route("/admin/donation/<int:donation_id>/status", methods=["POST"])
@admin_required
def admin_donation_status(donation_id):
    status = request.form.get("status", "").strip()
    if status in STATUSES:
        db = get_db()
        db.execute(
            "UPDATE donations SET status = ? WHERE id = ?", (status, donation_id)
        )
        db.commit()
        flash(tr("flash_status_changed"), "success")
    return redirect(url_for("admin"))


@app.route("/admin/need/<int:need_id>/delete", methods=["POST"])
@admin_required
def admin_need_delete(need_id):
    db = get_db()
    db.execute("DELETE FROM needs WHERE id = ?", (need_id,))
    db.commit()
    flash(tr("flash_need_deleted"), "success")
    return redirect(url_for("admin"))


@app.errorhandler(413)
def photo_too_big(error):
    flash(tr("flash_photo_big"), "error")
    return redirect(url_for("donate"))


init_db()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=True)
