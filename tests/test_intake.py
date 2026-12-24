from src.intake import extract_fields, missing_fields


def test_extracts_age_sex_and_duration():
    out = extract_fields("Saya perempuan usia 40 tahun, benjolan sudah 3 bulan")
    assert out["usia"] == 40 and out["usia_satuan"] == "tahun"
    assert out["jenis_kelamin"] == "perempuan"
    assert out["durasi"] == "3 bulan"


def test_extracts_male_and_weeks():
    out = extract_fields("laki-laki usia 23 tahun, kuku sakit sejak 2 minggu")
    assert out["jenis_kelamin"] == "laki-laki" and out["durasi"] == "2 minggu"


def test_missing_fields_when_absent():
    out = extract_fields("gatal di tangan")
    assert all(v is None for v in out.values())
    assert missing_fields(out) == ["usia", "jenis_kelamin", "durasi"]
