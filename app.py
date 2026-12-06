"""
app.py - Aplikasi utama AdSplit (Flask).

Cara jalan:
    flask --app app init-db     (sekali saja, membuat tabel)
    flask --app app run --debug

Coba buka:
    http://127.0.0.1:5000/promo?utm_source=instagram&utm_medium=cpc&utm_campaign=promo_desember
"""
import hmac
import os
import random
import uuid
from datetime import datetime
from functools import wraps

from flask import Flask, redirect, render_template, request, session, url_for

import kpi
import simulator
import utm
from models import Campaign, db, Event, Lead, UtmLink, Visitor

app = Flask(__name__)

# --- Konfigurasi -------------------------------------------------------------
# Nilai dibaca dari file .env (lihat .env.example). Tanpa .env, dipakai nilai bawaan
# di bawah ini (SQLite), jadi proyek tetap jalan di laptop yang baru di-clone.
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///adsplit.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "kunci-pengembangan-ganti-di-env")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin123")

db.init_app(app)

COOKIE_NAME = "adsplit_vid"
COOKIE_MAX_AGE = 60 * 60 * 24 * 30  # 30 hari


# --- Fungsi bantu -----------------------------------------------------------
def log_event(visitor, event_type):
    """Catat satu tahap funnel ke tabel events."""
    db.session.add(Event(visitor_id=visitor.id, event_type=event_type, variant=visitor.variant))


def get_current_visitor():
    """Ambil pengunjung dari cookie, atau None jika belum ada."""
    cookie_id = request.cookies.get(COOKIE_NAME)
    if not cookie_id:
        return None
    return Visitor.query.filter_by(cookie_id=cookie_id).first()


def admin_required(view):
    """Halaman yang dibungkus ini hanya bisa dibuka setelah login admin."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not session.get("is_admin"):
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapper


# --- Halaman publik ---------------------------------------------------------
@app.route("/")
def home():
    """
    Alamat utama web.
      - Pengunjung biasa  -> landing page (/promo)
      - Admin yang sudah login -> dashboard
    """
    if session.get("is_admin"):
        return redirect(url_for("dashboard"))
    return redirect(url_for("promo"))


@app.route("/admin")
def admin_entry():
    """
    Pintu masuk admin (bookmark alamat ini).
    Belum login -> halaman login, setelah login otomatis masuk dashboard.
    Sudah login -> langsung dashboard.
    """
    return redirect(url_for("dashboard"))   # dashboard dilindungi admin_required


@app.route("/promo")
def promo():
    """Landing page. Pengunjung baru diacak ke varian A/B, UTM disimpan."""
    visitor = get_current_visitor()
    is_new = visitor is None

    if is_new:
        visitor = Visitor(
            cookie_id=uuid.uuid4().hex,
            variant=random.choice(["A", "B"]),  # pembagian acak 50:50
            utm_source=request.args.get("utm_source"),
            utm_medium=request.args.get("utm_medium"),
            utm_campaign=request.args.get("utm_campaign"),
        )
        db.session.add(visitor)
        db.session.flush()  # supaya visitor.id terisi
        # Pengunjung baru = 1 click + 1 visit (reload halaman tidak menambah hitungan)
        log_event(visitor, "click")
        log_event(visitor, "visit")
        db.session.commit()

    # Halaman sama, isi beda: template memilih tampilan berdasarkan variant
    response = app.make_response(render_template("landing.html", variant=visitor.variant))
    if is_new:
        # TODO (Orang B): cookie ini baru boleh dipasang setelah user setuju di banner consent
        response.set_cookie(COOKIE_NAME, visitor.cookie_id, max_age=COOKIE_MAX_AGE, samesite="Lax")
    return response


@app.route("/lead", methods=["POST"])
def lead():
    """Terima form lead capture."""
    visitor = get_current_visitor()
    if visitor is None:
        return redirect(url_for("promo"))

    # Satu pengunjung hanya dihitung 1 lead
    if visitor.lead is None:
        age_raw = request.form.get("age", "").strip()
        db.session.add(Lead(
            visitor_id=visitor.id,
            name=request.form.get("name", "").strip(),
            email=request.form.get("email", "").strip(),
            city=request.form.get("city", "").strip(),
            age=int(age_raw) if age_raw.isdigit() else None,
        ))
        log_event(visitor, "lead")
        db.session.commit()
    return redirect(url_for("thanks"))


@app.route("/thanks")
def thanks():
    return render_template("thanks.html")


@app.route("/convert", methods=["POST"])
def convert():
    """Aksi akhir (misalnya klik 'Ambil Promo'). Dicatat sekali per pengunjung."""
    visitor = get_current_visitor()
    if visitor is not None:
        sudah = Event.query.filter_by(visitor_id=visitor.id, event_type="conversion").first()
        if sudah is None:
            log_event(visitor, "conversion")
            db.session.commit()
    return render_template("thanks.html", converted=True)


# --- Format tampilan (dipakai di template) ------------------------------------
@app.template_filter("rupiah")
def rupiah(value):
    if value is None:
        return "-"
    return "Rp " + f"{round(value):,}".replace(",", ".")


@app.template_filter("pct")
def pct(value, digits=2):
    if value is None:
        return "-"
    return f"{value * 100:.{digits}f}".replace(".", ",") + "%"


@app.template_filter("num")
def num(value):
    if value is None:
        return "-"
    return f"{round(value):,}".replace(",", ".")


@app.template_filter("ratio")
def ratio(value):
    if value is None:
        return "-"
    return f"{value:.2f}".replace(".", ",") + "x"


def greeting():
    """Sapaan sesuai jam di laptop."""
    hour = datetime.now().hour
    if hour < 11:
        return "Selamat pagi"
    if hour < 15:
        return "Selamat siang"
    if hour < 18:
        return "Selamat sore"
    return "Selamat malam"


# --- Dashboard admin -----------------------------------------------------------
@app.route("/dashboard")
@admin_required
def dashboard():
    """Dashboard KPI. TODO: tambah login admin sebelum demo/online."""
    channels = kpi.by_channel()
    max_roas = max([c["roas"] or 0 for c in channels] or [1]) or 1
    return render_template(
        "dashboard.html",
        greeting=greeting(),
        overall=kpi.overall(),
        funnel=kpi.funnel_steps(),
        ab=kpi.ab_test(),
        channels=channels,
        max_roas=max_roas,
        cities=kpi.segment_by_city(),
        ages=kpi.segment_by_age(),
    )


# --- Simulator anggaran iklan ---------------------------------------------------
@app.route("/simulator", methods=["GET", "POST"])
@admin_required
def simulator_page():
    values, errors, result, scen = simulator.defaults_from_data(), [], None, None
    if request.method == "POST":
        values, errors = simulator.parse_form(request.form)
        if not errors:
            result = simulator.simulate(**values)
            scen = simulator.scenarios(**values)
    return render_template("simulator.html", v=values, errors=errors, result=result, scen=scen)


# --- Generator tautan UTM -------------------------------------------------------
@app.route("/utm", methods=["GET", "POST"])
@admin_required
def utm_generator():
    form = request.form if request.method == "POST" else {}
    error, url = None, None
    if request.method == "POST":
        url, error = utm.build_utm_url(
            form.get("base_url"), form.get("utm_source"), form.get("utm_medium"),
            form.get("utm_campaign"), form.get("utm_content"),
        )
        if url:
            db.session.add(UtmLink(
                utm_source=utm.slugify(form.get("utm_source")),
                utm_medium=utm.slugify(form.get("utm_medium")),
                utm_campaign=utm.slugify(form.get("utm_campaign")),
                utm_content=utm.slugify(form.get("utm_content")) or None,
                url=url,
            ))
            db.session.commit()
    recent = UtmLink.query.order_by(UtmLink.id.desc()).limit(10).all()
    campaigns = [c.name for c in Campaign.query.order_by(Campaign.name)]
    default_base = url_for("promo", _external=True)
    return render_template("utm.html", form=form, error=error, url=url, recent=recent,
                           campaigns=campaigns, default_base=default_base)


# --- Login admin -----------------------------------------------------------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("is_admin"):
        return redirect(url_for("dashboard"))   # sudah login, tidak perlu form lagi
    error = None
    next_url = request.values.get("next", "")
    if not next_url.startswith("/") or next_url.startswith("//"):
        next_url = url_for("dashboard")   # cegah redirect ke situs lain
    if request.method == "POST":
        password = request.form.get("password", "")
        if hmac.compare_digest(password.encode(), ADMIN_PASSWORD.encode()):
            session["is_admin"] = True
            return redirect(next_url)
        error = "Password salah."
    return render_template("login.html", error=error, next_url=next_url)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# --- Perintah CLI -----------------------------------------------------------
@app.cli.command("init-db")
def init_db():
    """Buat semua tabel: flask --app app init-db"""
    db.create_all()
    print("Database dan tabel berhasil dibuat.")


if __name__ == "__main__":
    app.run(debug=True)