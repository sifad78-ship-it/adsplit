"""
models.py - Struktur tabel database AdSplit.

Dipakai lewat Flask-SQLAlchemy, jadi aman dipindah dari SQLite ke MySQL/PostgreSQL
cukup dengan mengganti SQLALCHEMY_DATABASE_URI di app.py.
"""
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

# Tahapan funnel (model AIDA): urutan ini dipakai di dashboard
FUNNEL_STAGES = ["impression", "click", "visit", "lead", "conversion"]


class Campaign(db.Model):
    """Satu kampanye iklan, misalnya 'promo_desember'."""
    __tablename__ = "campaigns"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)  # = utm_campaign
    product = db.Column(db.String(150))
    budget = db.Column(db.Float, default=0)          # total anggaran (Rp)
    value_per_conversion = db.Column(db.Float, default=0)  # pendapatan per konversi (untuk ROAS)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class AdCost(db.Model):
    """Biaya dan impression harian per kampanye + kanal (untuk CTR, CPA, ROAS)."""
    __tablename__ = "ad_costs"
    id = db.Column(db.Integer, primary_key=True)
    campaign_id = db.Column(db.Integer, db.ForeignKey("campaigns.id"), nullable=False)
    utm_source = db.Column(db.String(50))            # instagram, google, facebook, ...
    date = db.Column(db.Date, nullable=False)
    cost = db.Column(db.Float, default=0)            # biaya iklan hari itu (Rp)
    impressions = db.Column(db.Integer, default=0)


class Visitor(db.Model):
    """Satu pengunjung unik (dikenali lewat cookie) + varian A/B yang ia dapat."""
    __tablename__ = "visitors"
    id = db.Column(db.Integer, primary_key=True)
    cookie_id = db.Column(db.String(64), unique=True, nullable=False, index=True)
    variant = db.Column(db.String(1), nullable=False)  # 'A' atau 'B'
    utm_source = db.Column(db.String(50))
    utm_medium = db.Column(db.String(50))
    utm_campaign = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    events = db.relationship("Event", backref="visitor", lazy=True)
    lead = db.relationship("Lead", backref="visitor", uselist=False)


class Event(db.Model):
    """Setiap tahap funnel yang terekam: impression/click/visit/lead/conversion."""
    __tablename__ = "events"
    id = db.Column(db.Integer, primary_key=True)
    visitor_id = db.Column(db.Integer, db.ForeignKey("visitors.id"), nullable=False)
    event_type = db.Column(db.String(20), nullable=False, index=True)
    variant = db.Column(db.String(1))                # disalin dari visitor agar query lebih mudah
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Lead(db.Model):
    """Data dari form lead capture. Dipakai juga untuk segmentasi (kota, usia)."""
    __tablename__ = "leads"
    id = db.Column(db.Integer, primary_key=True)
    visitor_id = db.Column(db.Integer, db.ForeignKey("visitors.id"), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    city = db.Column(db.String(80))
    age = db.Column(db.Integer)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Consent(db.Model):
    """Audit log persetujuan cookie (UU PDP No. 27/2022)."""
    __tablename__ = "consents"
    id = db.Column(db.Integer, primary_key=True)
    cookie_id = db.Column(db.String(64), index=True)
    analytics = db.Column(db.Boolean, default=False)
    ads = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class UtmLink(db.Model):
    """Riwayat tautan UTM yang dibuat lewat generator."""
    __tablename__ = "utm_links"
    id = db.Column(db.Integer, primary_key=True)
    utm_source = db.Column(db.String(50), nullable=False)
    utm_medium = db.Column(db.String(50), nullable=False)
    utm_campaign = db.Column(db.String(100), nullable=False)
    utm_content = db.Column(db.String(100))
    url = db.Column(db.String(500), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
