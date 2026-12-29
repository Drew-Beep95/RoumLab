"""Nilai tetap dan lalai. Nilai konfigurasi sebenar (dokumen 8 bahagian 6) patut dibaca daripada config aplikasi."""
import re

STALE_THRESHOLD_MONTHS = 12          # stale_data_threshold
REVIEW_CYCLE_MONTHS = 3              # kb_review_cycle_months
REVIEW_CYCLE_MONTHS_REGULATORY = 1   # kb_review_cycle_months_regulatory
MAX_CHUNK_TOKENS = 500               # dokumen 6 bahagian 4.2
CHARS_PER_TOKEN = 3.5                # anggaran kasar untuk Bahasa Melayu; tiada tokenizer rasmi digunakan

import os
# Calon utama: voyage-4 (dokumentasi Voyage 2026-10-01). Boleh ditukar melalui APP_EMBEDDING_MODEL selepas ujian BM.
EMBEDDING_MODEL = os.environ.get("APP_EMBEDDING_MODEL", "voyage-4")
EMBEDDING_DIM = 1024                 # dikunci dalam schema.sql; voyage-4 menyokong 256/512/1024/2048, multilingual-2 hanya 1024

from .industri import IDS as INDUSTRY_IDS  # daftar tunggal: industri.json
COUNTRIES = {  # nama dalam tajuk dokumen 10 -> (kod, geography)
    "INDONESIA": ("ID", "Indonesia"),
    "SINGAPURA": ("SG", "Singapura"),
    "BRUNEI DARUSSALAM": ("BN", "Brunei Darussalam"),
    "THAILAND": ("TH", "Thailand"),
    "FILIPINA": ("PH", "Filipina"),
    "TIMUR TENGAH (ARAB SAUDI & UAE)": ("ME", "Arab Saudi dan UAE"),
}
SOURCE_TYPES = {
    "kerajaan rasmi": "official_government",
    "antarabangsa": "international",
    "industri atau media": "industry_media",
    "anggaran marketing tools": "app_estimate",
}
FREQUENCIES = {"tetap": "fixed", "tahunan": "annual", "suku_tahun": "quarterly", "bulanan": "monthly"}
RISK_LEVELS = {"biasa": "normal", "peraturan": "regulatory"}
AUDIENCES = {"pengguna baharu": "pengguna_baharu", "pemilik bisnes": "pemilik_bisnes", "semua": "both"}
AUTHORITIES = {"KKM", "JAKIM", "MITI", "SSM", "Kastam", "PBT", "KPM", "other"}

# label cap (BM) -> nama medan; lihat dokumen 6 bahagian 4.6
LABELS = {
    "Data setakat": "data_year_month",
    "Jenis sumber": "source_type",
    "Disemak oleh": "reviewed_by",
    "Tarikh semakan": "reviewed_on",
    "Semak seterusnya": "next_review",
    "Kekerapan berubah": "change_frequency",
    "Pihak berkuasa": "authority",
    "Sumber data": "source_data",
    "Sumber": "source",
    "Pautan sumber": "source_url",
    "Tahap risiko": "risk_level",
    "Khalayak": "audience",
    "Berkuat kuasa dari": "effective_from",
    "Berkuat kuasa hingga": "effective_until",
    "Sumber diterbitkan": "source_published_on",
    "Diambil pada": "retrieved_on",
    "Nota percanggahan": "conflict_note",
    "Nilai minimum": "value_min",
    "Nilai maksimum": "value_max",
    "Unit": "unit",
}
YM = re.compile(r"^(\d{4})-(0[1-9]|1[0-2])$")
