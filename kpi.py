"""
kpi.py - Semua perhitungan KPI AdSplit (tugas Orang A).

Rumus yang dipakai:
    CTR            = klik / impression
    Lead Rate      = lead / visit
    Conversion Rate= conversion / klik
    CPL            = biaya / lead
    CPA            = biaya / conversion
    ROAS           = pendapatan / biaya   (pendapatan = jumlah conversion x nilai per conversion)

Catatan penting:
  - Impression dan biaya iklan berasal dari tabel ad_costs (data platform iklan),
    dan TIDAK punya info varian A/B. Karena kedua varian menerima trafik dari iklan
    yang sama, biaya dibagi ke varian sesuai porsi klik masing-masing.
  - Segmentasi kota/usia memakai tabel leads, karena hanya lead yang mengisi form.
    Maka "conversion rate" per segmen = conversion / lead di segmen itu.
"""
import math
from collections import defaultdict

from sqlalchemy import func

from models import AdCost, Campaign, Event, Lead, Visitor, db

FUNNEL_LABELS = [
    ("impression", "Impression"),
    ("click", "Click"),
    ("visit", "Visit"),
    ("lead", "Lead"),
    ("conversion", "Conversion"),
]


def _div(a, b):
    """Pembagian aman: hasil None jika pembagi 0 atau tidak ada."""
    if a is None or not b:
        return None
    return a / b


# --- Pengambilan data mentah -------------------------------------------------
def _event_counts(group_col=None):
    """Jumlah event per tahap. Tanpa group_col -> {'click': n, ...}. Dengan group_col -> {grup: {...}}."""
    if group_col is None:
        rows = db.session.query(Event.event_type, func.count(Event.id)).group_by(Event.event_type).all()
        return {t: n for t, n in rows}
    rows = (
        db.session.query(group_col, Event.event_type, func.count(Event.id))
        .join(Visitor, Visitor.id == Event.visitor_id)
        .group_by(group_col, Event.event_type)
        .all()
    )
    out = defaultdict(dict)
    for grup, tipe, n in rows:
        out[grup][tipe] = n
    return out


def _revenue(group_col=None):
    """Pendapatan = jumlah conversion x nilai per conversion kampanye terkait."""
    q = (
        db.session.query(func.sum(Campaign.value_per_conversion))
        .select_from(Event)
        .join(Visitor, Visitor.id == Event.visitor_id)
        .join(Campaign, Campaign.name == Visitor.utm_campaign)
        .filter(Event.event_type == "conversion")
    )
    if group_col is None:
        return q.scalar() or 0
    rows = q.add_columns(group_col).group_by(group_col).all()
    return {grup: (total or 0) for total, grup in rows}


def _ad_totals():
    """Total impression dan biaya dari tabel ad_costs."""
    imp, cost = db.session.query(func.sum(AdCost.impressions), func.sum(AdCost.cost)).one()
    return (imp or 0), (cost or 0)


def _ad_by_source():
    rows = (
        db.session.query(AdCost.utm_source, func.sum(AdCost.impressions), func.sum(AdCost.cost))
        .group_by(AdCost.utm_source)
        .all()
    )
    return {src: (imp or 0, cost or 0) for src, imp, cost in rows}


def _metrics(counts, impressions, cost, revenue):
    """Susun semua KPI dari angka mentah."""
    clicks = counts.get("click", 0)
    visits = counts.get("visit", 0)
    leads = counts.get("lead", 0)
    conv = counts.get("conversion", 0)
    return {
        "impressions": impressions,
        "clicks": clicks,
        "visits": visits,
        "leads": leads,
        "conversions": conv,
        "cost": cost,
        "revenue": revenue,
        "ctr": _div(clicks, impressions) if impressions else None,
        "lead_rate": _div(leads, visits),
        "cr": _div(conv, clicks),
        "cpl": _div(cost, leads),
        "cpa": _div(cost, conv),
        "roas": _div(revenue, cost),
    }


# --- KPI yang dipakai dashboard ----------------------------------------------
def overall():
    """KPI keseluruhan semua kampanye."""
    impressions, cost = _ad_totals()
    return _metrics(_event_counts(), impressions, cost, _revenue())


def funnel():
    """Daftar (label, jumlah) untuk grafik funnel Impression -> Conversion."""
    impressions, _ = _ad_totals()
    counts = _event_counts()
    counts["impression"] = impressions
    return [(label, counts.get(key, 0)) for key, label in FUNNEL_LABELS]


def funnel_steps():
    """
    Funnel untuk tampilan: tiap tahap berisi jumlah, lebar batang (skala logaritmik,
    karena Impression jauh lebih besar dari tahap lain), dan persentase dari tahap sebelumnya.
    """
    rows = funnel()
    top = max((v for _, v in rows), default=0)
    steps, prev = [], None
    for label, value in rows:
        width = 100 * math.log10(value + 1) / math.log10(top + 1) if top > 1 else 0
        steps.append({
            "label": label,
            "value": value,
            "width": max(width, 3) if value else 0,
            "step_rate": _div(value, prev) if prev is not None else None,
        })
        prev = value
    return steps


def by_variant():
    """KPI per varian A/B. Biaya dibagi sesuai porsi klik tiap varian."""
    _, total_cost = _ad_totals()
    counts = _event_counts(Event.variant)
    revenue = _revenue(Event.variant)
    total_clicks = sum(c.get("click", 0) for c in counts.values())

    result = {}
    for v in ("A", "B"):
        c = counts.get(v, {})
        share = _div(c.get("click", 0), total_clicks) or 0
        result[v] = _metrics(c, None, total_cost * share, revenue.get(v, 0))
    return result


def by_channel():
    """KPI per kanal iklan (instagram, google, ...), diurutkan dari ROAS tertinggi."""
    counts = _event_counts(Visitor.utm_source)
    revenue = _revenue(Visitor.utm_source)
    ads = _ad_by_source()

    rows = []
    # Pengunjung tanpa UTM (mengetik alamat langsung) punya utm_source None
    for source in sorted(set(counts) | set(ads), key=lambda s: (s is None, s or "")):
        imp, cost = ads.get(source, (0, 0))
        m = _metrics(counts.get(source, {}), imp, cost, revenue.get(source, 0))
        m["source"] = source or "(tanpa UTM)"
        rows.append(m)
    rows.sort(key=lambda r: r["roas"] or 0, reverse=True)
    return rows


# --- Uji A/B -----------------------------------------------------------------
def z_test(x_a, n_a, x_b, n_b):
    """Uji Z dua proporsi. Mengembalikan (z, p_value dua sisi)."""
    if not n_a or not n_b:
        return 0.0, 1.0
    p_pool = (x_a + x_b) / (n_a + n_b)
    se = math.sqrt(p_pool * (1 - p_pool) * (1 / n_a + 1 / n_b))
    if se == 0:
        return 0.0, 1.0
    z = (x_b / n_b - x_a / n_a) / se
    p_value = math.erfc(abs(z) / math.sqrt(2))
    return z, p_value


def ab_test(alpha=0.05):
    """
    Bandingkan varian A dan B berdasarkan Lead Rate (lead / visit).
    Lead dipakai sebagai metrik utama karena jumlahnya lebih banyak dari conversion,
    sehingga ujinya lebih stabil.
    """
    v = by_variant()
    a, b = v["A"], v["B"]
    z, p_value = z_test(a["leads"], a["visits"], b["leads"], b["visits"])

    rate_a, rate_b = a["lead_rate"] or 0, b["lead_rate"] or 0
    uplift = _div(rate_b - rate_a, rate_a)
    leader = "B" if rate_b > rate_a else "A" if rate_a > rate_b else None
    significant = p_value < alpha

    if leader is None:
        message = "Kedua varian setara."
    elif significant:
        message = f"Varian {leader} menang secara signifikan (tingkat keyakinan {100 * (1 - alpha):.0f}%)."
    else:
        message = (f"Varian {leader} unggul, tetapi selisihnya BELUM signifikan secara statistik. "
                   "Perlu lebih banyak data sebelum memutuskan pemenang.")

    return {
        "metric": "Lead Rate (lead / visit)",
        "a": a, "b": b,
        "uplift": uplift,          # kenaikan B terhadap A (pecahan, mis. 0.215 = +21,5%)
        "z": z,
        "p_value": p_value,
        "alpha": alpha,
        "significant": significant,
        "leader": leader,
        "winner": leader if significant else None,
        "message": message,
    }


# --- Segmentasi audiens (2 variabel: kota dan usia) --------------------------
def _age_group(age):
    if age is None:
        return "Tidak diisi"
    if age <= 24:
        return "17-24 th"
    if age <= 34:
        return "25-34 th"
    return "35+ th"


def _segment(key_func):
    converted = {vid for (vid,) in db.session.query(Event.visitor_id).filter(Event.event_type == "conversion")}
    leads_by, conv_by = defaultdict(int), defaultdict(int)
    total = 0
    for lead in Lead.query.all():
        key = key_func(lead)
        leads_by[key] += 1
        total += 1
        if lead.visitor_id in converted:
            conv_by[key] += 1

    rows = [
        {
            "segment": key,
            "leads": n,
            "conversions": conv_by[key],
            "cr": _div(conv_by[key], n),
            "share": _div(n, total),
        }
        for key, n in leads_by.items()
    ]
    rows.sort(key=lambda r: r["leads"], reverse=True)
    return rows


def segment_by_city():
    return _segment(lambda lead: lead.city or "Tidak diisi")


def segment_by_age():
    rows = _segment(lambda lead: _age_group(lead.age))
    rows.sort(key=lambda r: r["segment"])   # urut dari usia muda ke tua
    return rows
