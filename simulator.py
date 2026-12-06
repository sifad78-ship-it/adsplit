"""
simulator.py - Simulator anggaran iklan AdSplit (tugas Orang A).

Alur hitungan:
    klik       = budget / CPC
    lead       = klik x lead rate
    conversion = lead x (lead -> conversion)
    pendapatan = conversion x nilai per conversion
    CPL        = budget / lead
    CPA        = budget / conversion
    ROAS       = pendapatan / budget
Semua persentase dimasukkan dalam satuan persen (mis. 9.5 artinya 9,5%).
"""
import kpi

FIELDS = {
    "budget": "Anggaran iklan",
    "cpc": "Biaya per klik (CPC)",
    "lead_rate_pct": "Lead rate",
    "lead_to_conv_pct": "Lead menjadi conversion",
    "value_per_conv": "Nilai per conversion",
}


def defaults_from_data():
    """Nilai awal form diambil dari data nyata di database, supaya simulasinya realistis."""
    o = kpi.overall()
    d = {
        "budget": 5_000_000,
        "cpc": round(o["cost"] / o["clicks"]) if o["clicks"] and o["cost"] else 2000,
        "lead_rate_pct": round(o["lead_rate"] * 100, 2) if o["lead_rate"] else 5,
        "lead_to_conv_pct": round(o["conversions"] / o["leads"] * 100, 2) if o["leads"] and o["conversions"] else 40,
        "value_per_conv": round(o["revenue"] / o["conversions"]) if o["conversions"] and o["revenue"] else 150_000,
    }
    return d


def parse_form(form):
    """Ubah isian form menjadi angka dan kumpulkan pesan error jika tidak valid."""
    values, errors = {}, []
    for key, label in FIELDS.items():
        raw = (form.get(key) or "").strip().replace(",", ".")
        try:
            number = float(raw)
        except ValueError:
            errors.append(f"{label} harus berupa angka.")
            continue
        values[key] = int(number) if number.is_integer() else number   # 5000000.0 -> 5000000

    if errors:
        return values, errors
    if values["budget"] <= 0:
        errors.append("Anggaran harus lebih besar dari 0.")
    if values["cpc"] <= 0:
        errors.append("CPC harus lebih besar dari 0.")
    if values["value_per_conv"] < 0:
        errors.append("Nilai per conversion tidak boleh negatif.")
    for key in ("lead_rate_pct", "lead_to_conv_pct"):
        if not 0 <= values[key] <= 100:
            errors.append(f"{FIELDS[key]} harus antara 0 dan 100 persen.")
    return values, errors


def simulate(budget, cpc, lead_rate_pct, lead_to_conv_pct, value_per_conv):
    clicks = budget / cpc
    leads = clicks * lead_rate_pct / 100
    conversions = leads * lead_to_conv_pct / 100
    revenue = conversions * value_per_conv
    return {
        "budget": budget,
        "clicks": clicks,
        "leads": leads,
        "conversions": conversions,
        "revenue": revenue,
        "cpl": budget / leads if leads else None,
        "cpa": budget / conversions if conversions else None,
        "roas": revenue / budget,
        "profit": revenue - budget,
        "verdict": verdict(revenue / budget),
    }


def verdict(roas):
    """Kalimat interpretasi singkat untuk dashboard dan laporan."""
    if roas < 1:
        return ("Belum balik modal (ROAS di bawah 1). Turunkan CPC, perbaiki landing page, "
                "atau tingkatkan nilai per conversion.")
    if roas < 3:
        return "Sudah untung tipis. Layak dilanjutkan sambil dioptimalkan (uji A/B, pilih kanal terbaik)."
    return "Sangat menguntungkan. Pertimbangkan menambah anggaran di kanal ini."


def scenarios(budget, cpc, lead_rate_pct, lead_to_conv_pct, value_per_conv):
    """Tiga skenario: lead rate turun 30%, sesuai input, naik 30%."""
    out = []
    for name, factor in (("Pesimis", 0.7), ("Realistis", 1.0), ("Optimis", 1.3)):
        r = simulate(budget, cpc, min(lead_rate_pct * factor, 100), lead_to_conv_pct, value_per_conv)
        r["name"] = name
        out.append(r)
    return out
