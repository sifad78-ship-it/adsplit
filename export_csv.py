"""
export_csv.py - Ekspor semua tabel ke file CSV (luaran wajib: dataset).

Jalankan:   python export_csv.py
Hasil:      folder dataset/ berisi satu file CSV per tabel
Berlaku untuk database apa pun (SQLite, MySQL, PostgreSQL) sesuai DATABASE_URL.
"""
import csv
import os

from app import app
from models import db

OUT_DIR = "dataset"


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    with app.app_context():
        for table in db.metadata.sorted_tables:
            rows = db.session.execute(table.select()).fetchall()
            path = os.path.join(OUT_DIR, f"{table.name}.csv")
            with open(path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow([c.name for c in table.columns])
                writer.writerows(rows)
            print(f"{table.name:<12}{len(rows):>7} baris  ->  {path}")


if __name__ == "__main__":
    main()
