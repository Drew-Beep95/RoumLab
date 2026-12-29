"""Ujian kamus produk (app/kamus/kamus.json dan baca.py): bentuk entri, satu fakta satu tempat, alias dan istilah sah."""
import copy, json, os, re, unittest
from app import build_page, data_agent, kamus, kb, kbdata, orchestrator, projection, safety, search, style
from app.kamus import baca

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def fail_kamus():
    with open(baca.FAIL, encoding="utf-8") as f:
        return json.load(f)


class TestBentukKamus(unittest.TestCase):
    def test_setiap_entri_ada_semua_medan_dan_bahasa_sah(self):
        data = fail_kamus()
        self.assertGreater(len(data["entri"]), 100)
        for e in data["entri"]:
            for m in baca.MEDAN_WAJIB:
                self.assertIn(m, e, e["kata"])
            self.assertIn(e["bahasa"], ("melayu", "inggeris", "rojak"))
            self.assertIn(e["kata"], e["ejaan_sah"])
            self.assertTrue(e["makna"].strip() and e["sumber"].strip())
            self.assertEqual(e["sumber"], "ditulis sendiri")  # kita tulis sendiri; tiada salinan sumber luar

    def test_ketiga_tiga_bahasa_ada_entri(self):
        self.assertEqual({e["bahasa"] for e in fail_kamus()["entri"]}, {"melayu", "inggeris", "rojak"})

    def test_tiada_sengkang_panjang_atau_pendek_dalam_kamus(self):
        teks = open(baca.FAIL, encoding="utf-8").read()
        self.assertFalse(style.has_dash(teks))

    def test_sahkan_menolak_entri_rosak(self):
        asas = fail_kamus()
        for ubah in (lambda d: d["entri"][0].pop("makna"), lambda d: d["entri"][0].update(bahasa="perancis"),
                     lambda d: d["entri"][0].update(ejaan_sah=["lain"]), lambda d: d["entri"].append(dict(d["entri"][0])),
                     lambda d: d["entri"][0].update(makna=" "), lambda d: d["entri"][0].update(peranan="ajaib"),
                     lambda d: d.pop("alias_kategori"), lambda d: d["entri"][0].update(varian=["sifar"])):
            d = copy.deepcopy(asas)
            ubah(d)
            with self.assertRaises(ValueError):
                baca.sahkan(d)

    def test_cari_tidak_peka_huruf_besar_dan_ruang(self):
        self.assertEqual([e["kata"] for e in baca.cari("  EMPAT ")], ["empat"])
        self.assertEqual([e["kata"] for e in baca.cari("customers")], ["customer"])  # varian
        self.assertEqual(baca.cari("tidak wujud"), [])


class TestSatuFaktaSatuTempat(unittest.TestCase):
    def test_label_status_daripada_kod_bukan_ditaip_dalam_fail(self):
        fail = {e["kata"] for e in fail_kamus()["entri"]}
        label = {e["kata"]: e for e in baca.entri() if e["jenis"] == "label status"}
        self.assertEqual(set(label), set(kb.STATUS_LABEL.values()) | {style.NO_DATA_LABEL})
        self.assertFalse(fail & set(label))
        for kod, nama in kb.STATUS_LABEL.items():
            self.assertEqual(label[nama]["kod"], kod)
            self.assertIn("app/kb.py", label[nama]["sumber"])

    def test_nama_industri_daripada_kod(self):
        nama = {e["kata"] for e in baca.entri() if e["jenis"] == "nama industri"}
        self.assertEqual(nama, set(kb.INDUSTRY_NAMES.values()))
        self.assertFalse(nama & {e["kata"] for e in fail_kamus()["entri"]})
        self.assertEqual(set(fail_kamus()["makna_terbitan"]["industri"]), set(kb.INDUSTRY_NAMES))

    def test_nama_medan_daripada_kod(self):
        medan = [e for e in baca.entri() if e["jenis"] == "nama medan"]
        self.assertEqual([e["kata"] for e in medan], list(projection.KNOWN_FIELDS))
        self.assertEqual(baca.nama_medan(), list(projection.KNOWN_FIELDS))
        for nama in ("unit_price", "unit_cost", "units_produced", "units_sold", "monthly_fixed_cost", "startup_capital"):
            self.assertIn(nama, baca.nama_medan())
        for e in medan:
            if e["kata"] in projection.FIELD_LABELS:
                self.assertEqual(e["makna"], projection.FIELD_LABELS[e["kata"]])

    def test_nama_bulan_satu_tempat(self):
        self.assertEqual(data_agent.MONTHS, kamus.nama_bulan("melayu"))
        self.assertEqual(len(data_agent.MONTHS), 12)
        self.assertEqual(data_agent.data_as_of("2025-03"), "data setakat Mac 2025")

    def test_perkataan_nombor_dan_skala_projek_ada(self):
        for kata in ("empat", "ratus", "ribu", "juta", "bilion", "four", "hundred", "thousand", "million", "billion", "sepuluh", "twenty"):
            self.assertTrue(baca.cari(kata), kata)

    def test_alias_hanya_dalam_kamus_tiada_salinan_kedua(self):
        for nama in ("CATEGORY_ALIASES", "CATEGORY_ALIASES_COST", "BUKAN_ALIAS"):
            self.assertFalse(hasattr(kbdata, nama), nama)
        sumber = open(os.path.join(ROOT, "app", "kbdata.py"), encoding="utf-8").read()
        self.assertNotRegex(sumber, r"^(CATEGORY_ALIASES|CATEGORY_ALIASES_COST|BUKAN_ALIAS)\s*=", )
        self.assertIsNot(kamus.CATEGORY_ALIASES, kamus.CATEGORY_ALIASES_COST)
        data = build_page.build(as_of="2026-10-01")
        self.assertEqual(data["category_aliases"], kamus.CATEGORY_ALIASES)
        self.assertEqual(data["category_aliases_cost"], kamus.CATEGORY_ALIASES_COST)
        self.assertIs(baca.CATEGORY_ALIASES, kamus.CATEGORY_ALIASES)

    def test_alias_dalam_fail_sama_dengan_yang_dipakai_enjin(self):
        d = fail_kamus()
        self.assertEqual(kamus.CATEGORY_ALIASES, d["alias_kategori"])
        self.assertEqual(kamus.CATEGORY_ALIASES_COST, d["alias_kategori_kos"])
        self.assertEqual(kamus.BUKAN_ALIAS, d["bukan_alias"])
        self.assertIn("kafe", kamus.CATEGORY_ALIASES["Cafe kecil"])
        self.assertIn("tudung saji", kamus.BUKAN_ALIAS)

    def test_data_agent_dan_orchestrator_ambil_daripada_kamus_yang_sama(self):
        rows = kbdata.load_rows()
        # Ubah kamus dan semua pengguna melihat perubahan itu: bukti hanya ada satu jadual.
        kamus.CATEGORY_ALIASES["Cafe kecil"].append("kedai uji kamus")
        try:
            self.assertEqual(kbdata.category_industries("modal kedai uji kamus", rows), ["fnb"])
            self.assertEqual(orchestrator.find_industry("modal kedai uji kamus", rows), "fnb")
            out, _ = kbdata.find_rows("modal kedai uji kamus", rows, ["fnb"])
            self.assertTrue(any(r["kategori"] == "Cafe kecil" for r in out))
            self.assertIn("kedai uji kamus", build_page.build(as_of="2026-10-01")["category_aliases"]["Cafe kecil"])
            res = search.search("modal kedai uji kamus", kb.load(as_of="2026-10-01"))
            self.assertTrue(any(r["kategori"] == "Cafe kecil" for r in res["data_rows"]))
        finally:
            kamus.CATEGORY_ALIASES["Cafe kecil"].remove("kedai uji kamus")

    def test_alias_tidak_bertindih_antara_kategori(self):
        for jadual in (kamus.CATEGORY_ALIASES, kamus.CATEGORY_ALIASES_COST):
            pemilik = {}
            for kat, nama in jadual.items():
                for a in nama:
                    self.assertEqual(pemilik.setdefault(a, kat), kat, "alias %r untuk dua kategori" % a)


class TestIstilahSahNasihat(unittest.TestCase):
    def test_istilah_sah_ditanda_dalam_kamus(self):
        sah = {e["kata"] for e in fail_kamus()["entri"] if e.get("kecuali_nasihat")}
        self.assertIn("pemegang saham", sah)
        self.assertIsNotNone(kamus.corak_kecuali_nasihat())

    def test_corak_hanya_memadan_frasa_penuh(self):
        c = kamus.corak_kecuali_nasihat()
        self.assertTrue(c.search("Hubungi Pemegang   Saham syarikat"))
        self.assertIsNone(c.search("pemegang sahamnya"))
        self.assertIsNone(c.search("beli saham"))

    def test_senarai_pengecualian_nasihat_dikunci(self):
        """Pengunci peraturan 4: senarai ditaip tepat di sini. Menambah atau membuang istilah dalam kamus.json mesti disertai
        perubahan ujian ini (keputusan Faz 2026-10-25), supaya pengecualian tidak melonggar tanpa disedari."""
        sah = {e["kata"] for e in fail_kamus()["entri"] if e.get("kecuali_nasihat")}
        self.assertEqual(sah, {"pemegang saham", "modal saham", "pulangan atas pelaburan"})

    def test_senarai_kata_nasihat_kekal_dalam_safety_bukan_kamus(self):
        self.assertTrue(safety.ADVICE_RE.search("melabur dalam saham"))
        self.assertIn("saham", safety.ADVICE_RE.pattern)
        self.assertNotIn("saham", {b for e in fail_kamus()["entri"] if e["jenis"] == "kata nasihat" for b in baca.bentuk(e)})
        self.assertFalse(any(e["jenis"] == "kata nasihat" for e in fail_kamus()["entri"]))


class TestFrasaBasi(unittest.TestCase):
    def test_bentuk(self):
        senarai = kamus.frasa_basi()
        self.assertTrue(senarai)
        for frasa, ganti in senarai:
            self.assertTrue(frasa.strip())
            self.assertTrue(ganti is None or isinstance(ganti, str))

    def test_senarai_frasa_basi_dikunci(self):
        """Senarai ditaip tepat di sini supaya membuang satu frasa daripada kamus.json tidak senyap-senyap melemahkan
        test_docs.py. Menambah frasa baharu mesti disertai perubahan ujian ini."""
        self.assertEqual({f for f, _ in kamus.frasa_basi()},
                         {"kadnya", "pada setiap baris jadual", "model lama", "kini 11 dengan dokumen 12",
                          "belum direkodkan dalam dokumen", "dikhaskan untuk reka bentuk UI/UX", "48 untuk app"})


class TestKataKunciTopikPengiraan(unittest.TestCase):
    def test_senarai_kata_kunci_topik_dikunci(self):
        """Senarai ditaip tepat di sini supaya mengubah kamus.json tidak senyap-senyap menukar topik yang dipilih (app/kira.py).
        Menambah atau membuang kata kunci mesti disertai perubahan ujian ini dan semakan pertembungan dalam test_kira.py."""
        self.assertEqual(baca.kata_kunci_topik(), {
            "margin": ["margin kasar", "gross margin"],
            "breakeven": ["breakeven unit", "unit pulang modal", "unit untuk pulang modal"],
            "cost_breakdown": ["pecahan kos", "cost breakdown", "agihan kos"],
            "comparison": ["perubahan peratus", "percent change", "beza peratus", "naik berapa peratus", "turun berapa peratus"],
            "contribution": ["margin sumbangan", "contribution margin"],
            "breakeven_rm": ["breakeven ringgit", "breakeven rm", "jualan pulang modal", "jualan untuk pulang modal", "margin keselamatan"],
            "pricing": ["markup", "mark up", "harga kos tambah", "margin sasaran", "cost plus"],
            "cogs": ["kos barang dijual", "cogs", "cost of goods sold"],
            "income_statement": ["penyata untung rugi", "income statement", "untung rugi ringkas"],
            "penyata_untung_rugi_berpaut": ["penyata berpaut", "untung rugi berpaut"],
            "aliran_tunai": ["aliran tunai", "cash flow statement"],
            "kunci_kira_kira": ["kunci kira-kira", "kunci kira kira", "balance sheet"],
            "ramalan": ["ramalan berbilang tempoh", "ramalan kewangan", "financial forecast"]})

    def test_kata_kerja_kira_dan_kata_tanpa_label_dikunci(self):
        self.assertEqual(baca.kata_kerja_kira(), ["kirakan", "hitungkan", "tolong kira", "tolong hitung", "sila kira", "sila hitung",
                                                  "boleh kira", "boleh hitung", "calculate", "please calculate"])
        self.assertEqual(baca.kata_kerja_kira_berpaut(), ["kira", "kirakan", "hitung", "hitungkan", "sediakan", "buatkan", "calculate", "prepare"])
        self.assertEqual(baca.penanda_penerangan(), ["cara", "bagaimana", "macam mana", "apa itu", "apakah", "terangkan", "maksud", "how to", "what is", "explain"])
        self.assertEqual(baca.kata_tanpa_label(), ["dan", "atau", "untuk", "ialah", "adalah", "yang", "dengan", "dari", "ke", "di", "pada", "saya",
                                                   "kami", "aku", "bagi", "jika", "kalau", "pula", "lagi", "and", "or", "the", "is", "for", "with",
                                                   "my", "our", "of", "to"])

    def test_sahkan_menolak_bahagian_pengiraan_yang_rosak(self):
        asas = fail_kamus()
        for ubah in (lambda d: d.pop("kata_kunci_topik"), lambda d: d.pop("kata_kerja_kira"), lambda d: d.pop("kata_tanpa_label"),
                     lambda d: d["kata_kunci_topik"].update(margin=[]), lambda d: d["kata_kunci_topik"].update(margin=[" "]),
                     lambda d: d.update(kata_kerja_kira="kirakan")):
            d = copy.deepcopy(asas)
            ubah(d)
            with self.assertRaises(ValueError):
                baca.sahkan(d)

    def test_pembaca_memulangkan_salinan(self):
        baca.kata_kunci_topik()["margin"].append("rosak")
        self.assertNotIn("rosak", baca.kata_kunci_topik()["margin"])


if __name__ == "__main__":
    unittest.main()
