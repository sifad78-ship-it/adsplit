"""
utm.py - Pembuat tautan UTM AdSplit (tugas Orang A).

Contoh hasil:
  http://127.0.0.1:5000/promo?utm_source=instagram&utm_medium=cpc&utm_campaign=promo_desember
"""
import re
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse


def slugify(text):
    """'Promo Desember 2026' -> 'promo_desember_2026' (huruf kecil, tanpa spasi/simbol)."""
    text = (text or "").strip().lower()
    text = re.sub(r"[^a-z0-9]+", "_", text)
    return text.strip("_")


def build_utm_url(base_url, source, medium, campaign, content=""):
    """Kembalikan (url, error). error = None jika berhasil."""
    base_url = (base_url or "").strip()
    parts = urlparse(base_url)
    if parts.scheme not in ("http", "https") or not parts.netloc:
        return None, "URL tujuan harus diawali http:// atau https://"

    utm = {
        "utm_source": slugify(source),
        "utm_medium": slugify(medium),
        "utm_campaign": slugify(campaign),
    }
    if slugify(content):
        utm["utm_content"] = slugify(content)

    # 3 parameter ini wajib (ketentuan tugas)
    for key in ("utm_source", "utm_medium", "utm_campaign"):
        if not utm[key]:
            return None, f"{key} wajib diisi."

    query = dict(parse_qsl(parts.query))   # pertahankan parameter lain yang sudah ada
    query.update(utm)
    return urlunparse(parts._replace(query=urlencode(query))), None
