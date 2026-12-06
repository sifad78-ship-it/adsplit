"""
seed.py - Membuat data dummy AdSplit (simulasi 30 hari terakhir).

Cara pakai (venv aktif, terminal di folder adsplit):
    python seed.py

PERINGATAN: script ini MENGHAPUS semua data lama di database lalu mengisinya ulang.
Hasilnya selalu sama di semua laptop (random seed tetap), jadi Orang A dan Orang B
akan melihat angka dashboard yang identik.

Data yang dihasilkan:
  - 2 kampanye, 5 kanal (instagram, google, facebook, tiktok, email)
  - 1.800 pengunjung (visitors), masing-masing dapat varian A atau B
  - >= 100 lead/pelanggan (leads) dengan kota dan usia untuk segmentasi
  - ribuan event funnel (click, visit, lead, conversion)
  - biaya dan impression harian (ad_costs) untuk CTR, CPA, dan ROAS
  - catatan persetujuan cookie (consents)
Dibuat agar varian B memang sedikit lebih bagus dari A, supaya tabel pemenang A/B
punya cerita yang bisa dianalisis.
"""
import math
import random
import uuid
from collections import Counter, defaultdict
from datetime import datetime, time, timedelta

from faker import Faker

from app import app
from models import AdCost, Campaign, Consent, Event, Lead, Visitor, db

SEED = 42
N_VISITORS = 1800
DAYS = 30

fake = Faker("id_ID")

# Karakter tiap kanal: porsi trafik, pengali konversi, biaya per klik (Rp), CTR iklan
SOURCES = {
    "instagram": dict(medium="cpc",        weight=0.28, cvr=1.10, cpc=1800, ctr=0.021),
    "google":    dict(medium="cpc",        weight=0.25, cvr=1.30, cpc=2500, ctr=0.035),
    "facebook":  dict(medium="cpc",        weight=0.20, cvr=0.90, cpc=1500, ctr=0.014),
    "tiktok":    dict(medium="cpc",        weight=0.15, cvr=0.80, cpc=1200, ctr=0.018),
    "email":     dict(medium="newsletter", weight=0.12, cvr=1.60, cpc=300,  ctr=0.060),
}

CAMPAIGNS = {
    "promo_desember":    dict(product="Paket Belajar Desain Online", weight=0.65, value=150000),
    "flash_sale_gajian": dict(product="Paket Belajar Desain Online", weight=0.35, value=120000),
}

# Kota dengan bobot (variabel segmentasi 1)
CITIES = {
    "Jakarta": 22, "Bandung": 14, "Surabaya": 12, "Medan": 8, "Semarang": 8,
    "Yogyakarta": 8, "Makassar": 6, "Palembang": 5, "Banjarmasin": 5,
    "Denpasar": 5, "Malang": 4, "Banjar": 3,
}

LEAD_RATE = {"A": 0.065, "B": 0.100}   # peluang visit menjadi lead
LEAD_TO_CONVERSION = 0.40              # peluang lead menjadi conversion


def pick(weighted):
    """Pilih satu kunci dari dict bobot."""
    return random.choices(list(weighted), weights=list(w for w in weighted.values()))[0]


def make_age():
    """Usia 17-50, paling banyak di usia mahasiswa/pekerja muda."""
    return max(17, min(50, int(random.gauss(25, 6))))


def age_multiplier(age):
    """Usia muda sedikit lebih responsif (variabel segmentasi 2)."""
    if age <= 24:
        return 1.20
    if age <= 34:
        return 1.00
    return 0.75


def random_time():
    """
    Waktu acak dalam DAYS hari terakhir.
    Dihitung mundur dari AKHIR hari ini (23:59), sehingga tanggal yang dihasilkan hanya
    bergantung pada tanggal hari ini, bukan jam saat script dijalankan. Dengan begitu
    pengelompokan data per hari (dan angka biaya/impression) selalu sama.
    """
    today_end = datetime.combine(datetime.utcnow().date(), time(23, 59))
    return today_end - timedelta(
        days=random.randint(0, DAYS - 1),
        hours=random.randint(0, 23),
        minutes=random.randint(0, 59),
    )


def main():
    random.seed(SEED)       # di dalam main() agar setiap pemanggilan menghasilkan data yang sama
    Faker.seed(SEED)
    with app.app_context():
        db.create_all()  # aman dijalankan walau tabel sudah ada

        # 1) Bersihkan data lama (urutan: anak dulu, induk belakangan)
        for model in (Event, Lead, Consent, AdCost, Visitor, Campaign):
            db.session.query(model).delete()
        db.session.commit()

        # 2) Kampanye
        campaigns = {}
        for name, c in CAMPAIGNS.items():
            campaigns[name] = Campaign(name=name, product=c["product"], value_per_conversion=c["value"])
            db.session.add(campaigns[name])
        db.session.flush()

        # 3) Pengunjung, event funnel, lead, consent
        clicks_per_day = defaultdict(int)   # (kampanye, kanal, tanggal) -> jumlah klik
        weights_src = {s: v["weight"] for s, v in SOURCES.items()}
        weights_camp = {n: c["weight"] for n, c in CAMPAIGNS.items()}

        used_emails = set()
        for _ in range(N_VISITORS):
            source = pick(weights_src)
            campaign = pick(weights_camp)
            variant = random.choice(["A", "B"])
            when = random_time()

            visitor = Visitor(
                cookie_id=uuid.UUID(int=random.getrandbits(128)).hex,
                variant=variant,
                utm_source=source,
                utm_medium=SOURCES[source]["medium"],
                utm_campaign=campaign,
                created_at=when,
            )
            db.session.add(visitor)
            db.session.flush()

            db.session.add(Event(visitor_id=visitor.id, event_type="click", variant=variant, created_at=when))
            db.session.add(Event(visitor_id=visitor.id, event_type="visit", variant=variant,
                                 created_at=when + timedelta(seconds=2)))
            clicks_per_day[(campaign, source, when.date())] += 1

            # Persetujuan cookie (sebagian setuju analytics, sebagian lagi juga setuju iklan)
            db.session.add(Consent(
                cookie_id=visitor.cookie_id,
                analytics=random.random() < 0.75,
                ads=random.random() < 0.45,
                created_at=when,
            ))

            # Apakah jadi lead?
            age = make_age()
            p_lead = LEAD_RATE[variant] * SOURCES[source]["cvr"] * age_multiplier(age)
            if random.random() < min(p_lead, 0.95):
                name = fake.name()
                email = f"{name.lower().replace(' ', '.').replace(',', '')}{random.randint(1, 99)}@example.com"
                while email in used_emails:
                    email = f"{random.randint(100, 999)}{email}"
                used_emails.add(email)

                lead_time = when + timedelta(minutes=random.randint(1, 10))
                db.session.add(Lead(
                    visitor_id=visitor.id, name=name, email=email,
                    city=pick(CITIES), age=age, created_at=lead_time,
                ))
                db.session.add(Event(visitor_id=visitor.id, event_type="lead", variant=variant, created_at=lead_time))

                if random.random() < LEAD_TO_CONVERSION:
                    db.session.add(Event(
                        visitor_id=visitor.id, event_type="conversion", variant=variant,
                        created_at=lead_time + timedelta(minutes=random.randint(1, 30)),
                    ))

        # 4) Biaya dan impression harian (dari jumlah klik per hari)
        total_cost = defaultdict(float)
        for (campaign, source, day), clicks in clicks_per_day.items():
            cfg = SOURCES[source]
            cost = clicks * cfg["cpc"] * random.uniform(0.85, 1.15)
            impressions = int(clicks / cfg["ctr"] * random.uniform(0.9, 1.1))
            db.session.add(AdCost(
                campaign_id=campaigns[campaign].id, utm_source=source, date=day,
                cost=round(cost), impressions=impressions,
            ))
            total_cost[campaign] += cost

        # Anggaran kampanye = total biaya dibulatkan ke atas ke Rp 500.000
        for name, camp in campaigns.items():
            camp.budget = math.ceil(total_cost[name] / 500000) * 500000

        db.session.commit()
        print_summary()


def print_summary():
    n = lambda model: db.session.query(model).count()
    print("\n=== Data dummy berhasil dibuat ===")
    print(f"campaigns : {n(Campaign)}")
    print(f"visitors  : {n(Visitor)}")
    print(f"leads     : {n(Lead)}   (syarat minimal 100 pelanggan)")
    print(f"events    : {n(Event)}   (syarat minimal 500 interaksi)")
    print(f"ad_costs  : {n(AdCost)}")
    print(f"consents  : {n(Consent)}")

    print("\nFunnel per varian:")
    print(f"{'Varian':<8}{'Visit':>7}{'Lead':>7}{'Konversi':>10}{'Lead/Visit':>12}")
    for v in ("A", "B"):
        c = Counter(e.event_type for e in Event.query.filter_by(variant=v))
        rate = c["lead"] / c["visit"] * 100
        print(f"{v:<8}{c['visit']:>7}{c['lead']:>7}{c['conversion']:>10}{rate:>11.2f}%")

    print("\nLead per kanal:")
    rows = Counter(db.session.get(Visitor, l.visitor_id).utm_source for l in Lead.query.all())
    for src, total in rows.most_common():
        print(f"  {src:<10}{total:>5}")
    print()


if __name__ == "__main__":
    main()
