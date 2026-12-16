"""Server pratinjau untuk Orang B: jalankan frontend tanpa menunggu backend Orang A.
Jalankan:  pip install flask  &&  python preview_app.py
Halaman:
  /?v=A atau /?v=B   landing page (tanpa ?v= = acak, disimpan di cookie)
  /dashboard         KPI dan grafik funnel (data contoh)
  /leads             daftar pendaftar (dari leads.csv)
  /privasi           kebijakan privasi
Nanti, route asli dipindah ke app.py milik Orang A (nama endpoint harus sama)."""
import csv
import os
import random
from datetime import datetime

from flask import Flask, render_template, request, redirect, url_for, make_response, jsonify

app = Flask(__name__)
LEADS_FILE = "leads.csv"


@app.route("/")
def landing():
    variant = request.args.get("v") or request.cookies.get("ab_variant") or random.choice(["A", "B"])
    if variant not in ("A", "B"):
        variant = "A"
    utm = {k: request.args.get(k, "") for k in ["utm_source", "utm_medium", "utm_campaign", "utm_content"]}
    page = "landing_a.html" if variant == "A" else "landing_b.html"
    resp = make_response(render_template(page, variant=variant, utm=utm))
    resp.set_cookie("ab_variant", variant, max_age=60 * 60 * 24 * 30)
    return resp


@app.route("/lead", methods=["POST"])
def submit_lead():
    row = {
        "waktu": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "varian": request.form.get("variant", ""),
        "nama": request.form.get("nama", ""),
        "email": request.form.get("email", ""),
        "kota": request.form.get("kota", ""),
        "usia": request.form.get("usia", ""),
        "utm_source": request.form.get("utm_source", ""),
        "utm_campaign": request.form.get("utm_campaign", ""),
    }
    baru = not os.path.exists(LEADS_FILE)
    with open(LEADS_FILE, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=row.keys())
        if baru:
            w.writeheader()
        w.writerow(row)
    return redirect(url_for("thanks", nama=row["nama"]))


@app.route("/terima-kasih")
def thanks():
    return render_template("thanks.html", nama=request.args.get("nama", ""))


@app.route("/privasi")
def privacy():
    return render_template("privacy.html")


@app.route("/api/consent", methods=["POST"])
def api_consent():
    print("CONSENT:", request.get_json())
    return jsonify(ok=True)


@app.route("/dashboard")
def dashboard():
    kpi = {"A": {"ctr": .021, "cr": .048, "cpa": 41500, "roas": 2.1},
           "B": {"ctr": .027, "cr": .061, "cpa": 33800, "roas": 2.9}}
    funnel = {"A": [1200, 980, 112, 47], "B": [1180, 1010, 148, 62]}
    return render_template("dashboard.html", kpi=kpi, funnel=funnel)


@app.route("/leads")
def leads():
    rows = []
    if os.path.exists(LEADS_FILE):
        with open(LEADS_FILE, encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
    return render_template("leads.html", rows=rows)


if __name__ == "__main__":
    app.run(debug=True)
