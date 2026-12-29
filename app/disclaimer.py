"""Penyuntik disclaimer (dokumen 7 aliran kerja; dokumen 9 bahagian 2 "Kawalan" nombor 2): disclaimer ditulis tetap oleh sistem, bukan model.
Setiap mesej membawa `DISCLAIMER` dalam medan `disclaimer`; laporan penuh juga membawanya di hujung teks, dan bila ada unjuran
disclaimer unjuran (`projection.DISCLAIMER`) ditambah. Teks halaman awam dijaga oleh `app/tests/test_rules.py`."""
from . import projection

DISCLAIMER = "Maklumat penyelidikan sahaja, bukan nasihat kewangan, pelaburan, undang-undang atau cukai."


def inject(text, report, projection_shown):
    """Pulang (teks, medan disclaimer). `projection_shown` benar jika blok unjuran masih ada dalam teks selepas semakan."""
    field = DISCLAIMER + ((" " + projection.DISCLAIMER) if projection_shown else "")
    if report:
        text = text.rstrip() + "\n\n" + DISCLAIMER
        if projection_shown and projection.DISCLAIMER not in text:
            text += " " + projection.DISCLAIMER
    return text, field
