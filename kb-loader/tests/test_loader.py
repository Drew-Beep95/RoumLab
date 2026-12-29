import unittest, json, os, sys, copy
import hashlib
from pathlib import Path
from uuid import uuid4
import shutil
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from kb_loader.parse import RawRecord, parse_document
from kb_loader.build import build_record, longest_common_run, split_chunks, estimate_tokens
from kb_loader.pipeline import run
from kb_loader.embed_store import plan_upserts
from kb_loader.dates import add_months
from kb_loader.staging import stage_candidate
from kb_loader.source import read_source, relabel

DOC = os.environ.get("APP_DOC10") or os.path.join(os.path.dirname(__file__), "..", "..", "docs", "10-kb")
AS_OF = "2026-10-01"
CAP = "> Data setakat: tidak diketahui (anggaran) | Jenis sumber: anggaran Marketing Tools | Disemak oleh: belum disemak | Semak seterusnya: 2026-12 | Kekerapan berubah: tahunan"


def raw(cap=CAP, body=("- Pasaran = RM5 bilion (2025)",), maksud="Bahagian ini menerangkan saiz pasaran RM5 bilion.",
        impl="Pilih niche yang jelas.", no=1, kind="industry_kb", key="fnb"):
    r = RawRecord(kind, key, no, "Saiz Pasaran", 1)
    r.cap_line, r.maksud, r.implikasi, r.body = cap, maksud, impl, list(body)
    return r


def cap_with(**changes):
    """ganti atau buang label; nilai None = buang"""
    parts = [p.strip() for p in CAP[1:].strip().split(" | ")]
    d = dict(p.split(": ", 1) for p in parts)
    for k, v in changes.items():
        k = k.replace("_", " ")
        if v is None:
            d.pop(k, None)
        else:
            d[k] = v
    return "> " + " | ".join(f"{k}: {v}" for k, v in d.items())


class RealDocument(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = run(read_source(DOC), AS_OF)

    def test_counts(self):
        s = self.res["summary"]
        from kb_loader.industri import INDUSTRI
        self.assertEqual(s["by_type"], {"industry_kb": 16 * len(INDUSTRI), "regional": 6, "framework": 4})

    def test_no_errors(self):
        self.assertEqual(self.res["errors"], [])

    def test_all_cap_lines_present_and_meaning_everywhere(self):
        for r in self.res["records"]:
            if r["type"] != "framework":
                self.assertTrue(r["meaning"] and r["sme_implication"], r["id"])

    def test_defaults_before_any_review(self):
        for r in self.res["records"]:
            if r["type"] != "framework":
                self.assertEqual(r["status"], "estimate", r["id"])
                self.assertEqual(r["data_year_month"], "unknown", r["id"])
                self.assertTrue(r["needs_verification"], r["id"])

    def test_regulatory_only_on_section_12(self):
        reg = [r for r in self.res["records"] if r["risk_level"] == "regulatory"]
        self.assertEqual(len(reg), 12)
        self.assertTrue(all(r["section_no"] == 12 for r in reg))

    def test_authority_placeholder_is_null(self):
        for r in self.res["records"]:
            if r["section_no"] == 12:
                self.assertIsNone(r["authority"])

    def test_chunks_within_limit_and_ids_unique(self):
        self.assertTrue(all(c["approx_tokens"] <= 500 for c in self.res["chunks"]))
        keys = [(c["id"], c["chunk_no"]) for c in self.res["chunks"]]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual(len({r["id"] for r in self.res["records"]}), len(self.res["records"]))

    def test_chunks_cover_whole_text(self):
        for r in self.res["records"]:
            joined = "\n".join(c["chunk_text"] for c in self.res["chunks"] if c["id"] == r["id"])
            self.assertEqual(joined.replace("\n", ""), r["text"].replace("\n", ""), r["id"])

    def test_metadata_repeated_on_every_chunk(self):
        for c in self.res["chunks"]:
            if c["chunk_total"] > 1:
                self.assertTrue(c["meaning"] and c["status"] and c["country"])

    def test_deterministic(self):
        again = run(read_source(DOC), AS_OF)
        self.assertEqual([c["content_hash"] for c in again["chunks"]], [c["content_hash"] for c in self.res["chunks"]])


class Rules(unittest.TestCase):
    """padan dengan ujian 43 hingga 48, 55 dan 56 dalam dokumen 9"""

    def build(self, r, as_of=AS_OF):
        return build_record(r, as_of)

    def test43_missing_required_fields_rejected(self):
        for lab in ("Data setakat", "Jenis sumber", "Semak seterusnya"):
            rec, errs, _ = self.build(raw(cap=cap_with(**{lab: None})))
            self.assertTrue(any(lab in e for e in errs), lab)

    def test43b_unknown_label_and_duplicate_rejected(self):
        _, errs, _ = self.build(raw(cap=CAP + " | Warna: biru"))
        self.assertTrue(any("tidak dikenali" in e for e in errs))
        _, errs, _ = self.build(raw(cap=CAP + " | Disemak oleh: Ali"))
        self.assertTrue(any("berulang" in e for e in errs))

    def test44_stale_when_data_too_old_or_review_passed(self):
        rec, errs, _ = self.build(raw(cap=cap_with(Data_setakat="2025-06", Jenis_sumber="kerajaan rasmi", Sumber="DOSM")))
        self.assertEqual(errs, [])
        self.assertEqual(rec["status"], "stale")           # 16 bulan
        rec, _, _ = self.build(raw(cap=cap_with(Data_setakat="2026-03", Jenis_sumber="kerajaan rasmi", Sumber="DOSM", Semak_seterusnya="2026-05")))
        self.assertEqual(rec["status"], "stale")           # semakan sudah lepas
        rec, _, _ = self.build(raw(cap=cap_with(Data_setakat="2026-03", Jenis_sumber="kerajaan rasmi", Sumber="DOSM")))
        self.assertEqual(rec["status"], "sourced")

    def test_source_required_when_not_estimate(self):
        _, errs, _ = self.build(raw(cap=cap_with(Data_setakat="2026-03", Jenis_sumber="kerajaan rasmi")))
        self.assertTrue(any("Sumber wajib" in e for e in errs))

    def test_unknown_date_is_estimate_never_invented(self):
        rec, _, _ = self.build(raw())
        self.assertEqual(rec["data_year_month"], "unknown")
        self.assertEqual(rec["status"], "estimate")

    def test47_frequency_first_word_only(self):
        rec, errs, _ = self.build(raw(cap=cap_with(Kekerapan_berubah="bulanan (SQL DOSM)")))
        self.assertEqual(rec["change_frequency"], "monthly"); self.assertEqual(errs, [])
        rec, _, _ = self.build(raw(cap=cap_with(Kekerapan_berubah="tahunan (kadar tukaran: bulanan, SQL)")))
        self.assertEqual(rec["change_frequency"], "annual")
        _, errs, _ = self.build(raw(cap=cap_with(Kekerapan_berubah="kadang-kadang")))
        self.assertTrue(errs)

    def test48_value_range(self):
        _, errs, _ = self.build(raw(cap=CAP + " | Nilai minimum: 10 | Nilai maksimum: 5 | Unit: RM"))
        self.assertTrue(any("value_min lebih besar" in e for e in errs))
        _, errs, _ = self.build(raw(cap=CAP + " | Nilai minimum: 1 | Nilai maksimum: 5"))
        self.assertTrue(any("Unit wajib" in e for e in errs))
        _, errs, _ = self.build(raw(cap=CAP + " | Nilai minimum: 1 | Nilai maksimum: 5 | Unit: RM"))
        self.assertEqual(errs, [])

    def test55_regulatory_review_cycle(self):
        rec, errs, warns = self.build(raw(cap=cap_with(Tarikh_semakan="2026-10", Semak_seterusnya=None) + " | Tahap risiko: peraturan"))
        self.assertEqual(errs, []); self.assertEqual(rec["next_review"], "2026-11")
        rec, errs, _ = self.build(raw(cap=cap_with(Tarikh_semakan="2026-10", Semak_seterusnya=None)))
        self.assertEqual(rec["next_review"], "2027-01")
        rec, _, warns = self.build(raw(cap=cap_with(Tarikh_semakan="2026-10", Semak_seterusnya="2026-12")))
        self.assertTrue(any("diganti" in w for w in warns)); self.assertEqual(rec["next_review"], "2027-01")

    def test56_effective_dates(self):
        _, errs, _ = self.build(raw(cap=CAP + " | Berkuat kuasa dari: 2027-01 | Berkuat kuasa hingga: 2026-06"))
        self.assertTrue(any("effective_until lebih awal" in e for e in errs))
        rec, errs, _ = self.build(raw(cap=cap_with(Data_setakat="2026-08", Jenis_sumber="kerajaan rasmi", Sumber="MITI") + " | Berkuat kuasa hingga: 2026-09"))
        self.assertEqual(rec["status"], "stale")

    def test_audience_and_risk_defaults_and_validation(self):
        rec, _, _ = self.build(raw())
        self.assertEqual((rec["risk_level"], rec["audience"]), ("normal", "both"))
        rec, errs, _ = self.build(raw(cap=CAP + " | Khalayak: pengguna baharu | Tahap risiko: peraturan"))
        self.assertEqual((rec["risk_level"], rec["audience"], errs), ("regulatory", "pengguna_baharu", []))
        _, errs, _ = self.build(raw(cap=CAP + " | Khalayak: kawan-kawan"))
        self.assertTrue(errs)

    def test_conflict_note_and_authority(self):
        rec, _, _ = self.build(raw(cap=CAP + " | Nota percanggahan: Mordor 13.05% lawan sumber lain 13.26%"))
        self.assertIn("13.05%", rec["conflict_note"])
        rec, errs, _ = self.build(raw(cap=CAP + " | Pihak berkuasa: KKM, JAKIM", no=12))
        self.assertEqual((rec["authority"], errs), (["KKM", "JAKIM"], []))
        _, errs, _ = self.build(raw(cap=CAP + " | Pihak berkuasa: KKM, LHDN", no=12))
        self.assertTrue(errs)

    def test_numbers_in_meaning_must_exist_in_section(self):
        _, errs, _ = self.build(raw(maksud="Pasaran RM5 bilion dan 99% pembeli."))
        self.assertTrue(any("'99'" in e for e in errs))

    def test_copy_detection(self):
        src = "Pasaran makanan Malaysia dianggar USD 61 bilion pada tahun 2025 menurut anggaran Statista yang dipetik oleh media tempatan"
        self.assertGreaterEqual(longest_common_run(src, src), 12)
        self.assertLess(longest_common_run("Bahagian ini memberi gambaran saiz pasaran", src), 12)
        _, _, warns = self.build(raw(body=(src,), maksud=src))
        self.assertTrue(any("menyalin" in w for w in warns))
        _, errs, _ = build_record(raw(body=(src,), maksud=src), AS_OF, strict_copy=True)
        self.assertTrue(any("menyalin" in e for e in errs))

    def test_missing_maksud_or_implication(self):
        _, errs, _ = self.build(raw(maksud=None))
        self.assertTrue(any("Maksud" in e for e in errs))

    def test_framework_exempt_from_cap(self):
        r = RawRecord("framework", "business-strategy", None, "Business Strategy", 1); r.body = ["- Porter's Five Forces"]
        rec, errs, _ = build_record(r, AS_OF)
        self.assertEqual(errs, []); self.assertIsNone(rec["status"]); self.assertFalse(rec["needs_verification"])

    def test_incomplete_industry_detected(self):
        doc = "## INDUSTRY 1: F&B\n\n### 1. Saiz Pasaran\n" + CAP + "\n> Maksud: a\n> Implikasi untuk SME: b\n- x 1\n"
        res = run(doc, AS_OF)
        self.assertTrue(any("tidak lengkap" in e for e in res["errors"]))

    def test_missing_cap_line_reported_not_crash(self):
        """regresi: baris cap tiada pernah menyebabkan KeyError pada ringkasan"""
        doc = read_source(DOC)
        i = doc.index("> Data setakat"); j = doc.index("\n", i) + 1
        res = run(doc[:i] + doc[j:], AS_OF)
        self.assertTrue(any("baris cap tiada" in e for e in res["errors"]))
        self.assertEqual(res["summary"]["records"], 202)

    def test_chunking_never_cuts_a_line(self):
        rec = {"text": "\n".join(f"- baris {i} " + "x" * 300 for i in range(20))}
        chunks = split_chunks(rec)
        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(estimate_tokens(c) <= 500 for c in chunks))
        self.assertEqual("\n".join(chunks), rec["text"])


class Store(unittest.TestCase):
    def test_plan_upserts(self):
        res = run(read_source(DOC), AS_OF)
        first = plan_upserts({}, res["chunks"])
        self.assertTrue(all(a[0] == "insert" for a in first))
        existing = {a[1]: {"version": 1, "content_hash": a[3]} for a in first}
        self.assertTrue(all(a[0] == "skip" for a in plan_upserts(existing, res["chunks"])))
        changed = copy.deepcopy(res["chunks"])
        for c in changed:
            if c["id"] == "kb-fnb-01":
                c["content_hash"] = "berubah"
        acts = {a[1]: a for a in plan_upserts(existing, changed)}
        self.assertEqual(acts["kb-fnb-01"][:4], ("supersede", "kb-fnb-01", 1, 2))
        self.assertEqual(sum(1 for a in acts.values() if a[0] != "skip"), 1)


class CandidateStaging(unittest.TestCase):
    def setUp(self):
        self.destination = Path(__file__).parent / f".candidate-stage-test-{uuid4().hex}"
        self.source = Path(__file__).resolve()
        self.input_bytes = b"input supplied by the operator"
        self.result = {
            "records": [{
                "source": "Sumber rasmi yang telah disenaraikan",
                "source_url": "https://example.invalid/source",
                "source_type": "official",
                "data_year_month": "2026-09",
                "source_published_on": "2026-09",
                "retrieved_on": None,
            }],
            "chunks": [{"id": "candidate-1", "chunk_text": "kandungan calon"}],
            "summary": {"chunks": 1},
            "errors": [],
            "warnings": [],
        }

    def tearDown(self):
        if self.destination.exists():
            shutil.rmtree(self.destination)

    def test_writes_unapproved_candidate_with_provenance_and_source_metadata(self):
        manifest, reused = stage_candidate(
            str(self.destination), str(self.source), self.input_bytes, self.result
        )
        self.assertFalse(reused)
        self.assertEqual(manifest["status"], "unapproved")
        self.assertEqual(manifest["input_sha256"], hashlib.sha256(self.input_bytes).hexdigest())
        self.assertTrue(manifest["generated_at"])
        self.assertEqual(manifest["source_metadata"][0]["source_type"], "official")
        self.assertFalse(manifest["review"]["independent_reviewer"]["approved"])
        self.assertFalse(manifest["review"]["independent_reviewer"]["sources_reopened"])
        self.assertIsNone(manifest["review"]["independent_reviewer"]["reviewer"])
        self.assertFalse(manifest["review"]["faz_approval"]["approved"])
        self.assertIsNone(manifest["review"]["faz_approval"]["approved_by"])
        self.assertTrue((self.destination / "candidate-chunks.jsonl").exists())
        self.assertTrue((self.destination / "candidate-report.json").exists())
        staged_chunk = json.loads((self.destination / "candidate-chunks.jsonl").read_text(encoding="utf-8"))
        self.assertEqual(staged_chunk["candidate_status"], "unapproved")

    def test_repeat_is_idempotent_and_does_not_overwrite(self):
        first, reused = stage_candidate(
            str(self.destination), str(self.source), self.input_bytes, self.result
        )
        before = (self.destination / "candidate.json").read_bytes()
        again, reused = stage_candidate(
            str(self.destination), str(self.source), self.input_bytes, self.result
        )
        self.assertTrue(reused)
        self.assertEqual(first, again)
        self.assertEqual(before, (self.destination / "candidate.json").read_bytes())

    def test_different_input_refuses_existing_directory(self):
        stage_candidate(str(self.destination), str(self.source), self.input_bytes, self.result)
        before = (self.destination / "candidate-chunks.jsonl").read_bytes()
        with self.assertRaises(FileExistsError):
            stage_candidate(str(self.destination), str(self.source), b"different", self.result)
        self.assertEqual(before, (self.destination / "candidate-chunks.jsonl").read_bytes())

    def test_cli_rejects_embedding_with_candidate_mode(self):
        from kb_loader.cli import main
        with self.assertRaises(SystemExit):
            main([
                "--input", str(self.source),
                "--stage-candidate", str(self.destination),
                "--embed",
            ])
        self.assertFalse(self.destination.exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)


class TestLengkapIndustri(unittest.TestCase):
    def test_industri_hilang_ditolak(self):
        import os, re
        from kb_loader.pipeline import run
        txt = read_source(DOC)
        i = txt.index("## INDUSTRY 11")
        m = re.search(r"\n## (?!INDUSTRY 11)", txt[i + 5:])
        cut = txt[:i] + (txt[i + 5 + m.start():] if m else "")
        res = run(cut)
        errs = res[1] if isinstance(res, tuple) else res.get("errors", [])
        self.assertTrue(any("manufacturing" in e for e in errs))
