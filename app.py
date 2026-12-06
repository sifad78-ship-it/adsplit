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

from flask import Flask, jsonify, redirect, render_template, request, session, url_for

import kpi
import simulator
import utm
from models import Campaign, Consent, db, Event, Lead, UtmLink, Visitor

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
# Nama endpoint (landing, submit_lead, thanks, privacy, api_consent) sengaja sama dengan
# yang dipakai template Orang B, jadi url_for('...') di template-nya langsung bekerja.
UTM_KEYS = ("utm_source", "utm_medium", "utm_campaign", "utm_content")


def clean(value, limit):
    return (value or "").strip()[:limit]


def utm_from(source):
    """Ambil parameter UTM dari args/form/json."""
    return {k: clean(source.get(k), 100) for k in UTM_KEYS}


def create_visitor(variant, utm):
    """Pengunjung baru = 1 click + 1 visit (reload tidak menambah hitungan)."""
    visitor = Visitor(
        cookie_id=uuid.uuid4().hex, variant=variant,
        utm_source=utm.get("utm_source") or None,
        utm_medium=utm.get("utm_medium") or None,
        utm_campaign=utm.get("utm_campaign") or None,
    )
    db.session.add(visitor)
    db.session.flush()
    log_event(visitor, "click")
    log_event(visitor, "visit")
    return visitor


def remember_visitor(response, visitor):
    response.set_cookie(COOKIE_NAME, visitor.cookie_id, max_age=COOKIE_MAX_AGE, samesite="Lax")


@app.route("/")
def home():
    """Pengunjung -> landing page. Admin yang sudah login -> dashboard."""
    if session.get("is_admin"):
        return redirect(url_for("dashboard"))
    return redirect(url_for("landing"))


@app.route("/admin")
def admin_entry():
    """Pintu masuk admin: belum login -> halaman login, lalu otomatis ke dashboard."""
    return redirect(url_for("dashboard"))


@app.route("/promo", endpoint="landing")
def landing():
    """
    Landing page A/B. Pengunjung HANYA dicatat dan diberi cookie adsplit_vid setelah
    menekan "Terima" di banner cookie. Tambahkan ?v=A atau ?v=B untuk pratinjau tanpa pencatatan.
    """
    utm = utm_from(request.args)
    visitor = get_current_visitor()
    preview = request.args.get("v")
    new_visitor = False

    if preview in ("A", "B"):
        variant = preview
    elif visitor is not None:
        variant = visitor.variant
    elif request.cookies.get("consent") == "accepted":
        visitor = create_visitor(random.choice(["A", "B"]), utm)
        db.session.commit()
        variant, new_visitor = visitor.variant, True
    else:
        variant = random.choice(["A", "B"])   # belum setuju: tampilkan saja, jangan catat

    page = "landing_a.html" if variant == "A" else "landing_b.html"
    response = app.make_response(render_template(page, variant=variant, utm=utm))
    if new_visitor:
        remember_visitor(response, visitor)
    return response


@app.route("/api/consent", methods=["POST"])
def api_consent():
    """Dipanggil consent.js saat pengunjung menekan Terima/Tolak."""
    data = request.get_json(silent=True) or {}
    accepted = data.get("choice") == "accepted"
    visitor = get_current_visitor()
    response = jsonify(ok=True)

    if accepted and visitor is None:
        variant = data.get("variant") if data.get("variant") in ("A", "B") else random.choice(["A", "B"])
        visitor = create_visitor(variant, utm_from(data))
        remember_visitor(response, visitor)
    if not accepted and visitor is not None:
        response.delete_cookie(COOKIE_NAME)    # cabut persetujuan = hapus pengenal

    db.session.add(Consent(cookie_id=visitor.cookie_id if visitor else None, analytics=accepted, ads=accepted))
    db.session.commit()
    return response


@app.route("/lead", methods=["POST"], endpoint="submit_lead")
def submit_lead():
    """Form pendaftaran. Checkbox 'setuju' adalah persetujuan eksplisit atas pemrosesan datanya."""
    if not request.form.get("setuju"):
        return redirect(url_for("landing"))

    visitor = get_current_visitor()
    if visitor is None:   # menolak/belum menjawab banner, tapi mengisi form dengan persetujuan sendiri
        variant = request.form.get("variant")
        visitor = create_visitor(variant if variant in ("A", "B") else random.choice(["A", "B"]),
                                 utm_from(request.form))

    nama = clean(request.form.get("nama"), 100)
    if visitor.lead is None:   # satu pengunjung = satu lead
        usia = clean(request.form.get("usia"), 3)
        db.session.add(Lead(
            visitor_id=visitor.id, name=nama, email=clean(request.form.get("email"), 120),
            city=clean(request.form.get("kota"), 80), age=int(usia) if usia.isdigit() else None,
        ))
        log_event(visitor, "lead")
    db.session.commit()

    session["lead_visitor"] = visitor.id
    session["lead_name"] = nama
    return redirect(url_for("thanks"))


@app.route("/terima-kasih", endpoint="thanks")
def thanks():
    return render_template("thanks.html", nama=session.get("lead_name", ""), converted=False)


@app.route("/convert", methods=["POST"])
def convert():
    """Aksi akhir (konfirmasi langganan). Dicatat sekali per pengunjung yang sudah menjadi lead."""
    visitor = get_current_visitor()
    if visitor is None and session.get("lead_visitor"):
        visitor = db.session.get(Visitor, session["lead_visitor"])
    if visitor is not None and visitor.lead is not None:
        if Event.query.filter_by(visitor_id=visitor.id, event_type="conversion").first() is None:
            log_event(visitor, "conversion")
            db.session.commit()
    return render_template("thanks.html", nama=session.get("lead_name", ""), converted=True)


@app.route("/privasi", endpoint="privacy")
def privacy():
    return render_template("privacy.html")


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


# --- Daftar lead (admin) ---------------------------------------------------------
@app.route("/leads")
@admin_required
def leads_page():
    rows = (db.session.query(Lead, Visitor).join(Visitor, Visitor.id == Lead.visitor_id)
            .order_by(Lead.id.desc()).limit(300).all())
    return render_template("leads.html", rows=rows, total=Lead.query.count())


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
    default_base = url_for("landing", _external=True)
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
