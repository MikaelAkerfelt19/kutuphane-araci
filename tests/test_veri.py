"""Veri katmanı testleri: CSV okuma, bozuk satır atlama, hatalı dosya."""

from datetime import date
from pathlib import Path

import pytest

from kutuphane.veri import VeriHatasi, kutuphaneyi_yukle

BUGUN = date(2026, 12, 4)


def dosyalari_yaz(klasor: Path, odunc: str) -> None:
    """Test klasörüne küçük bir örnek veri seti yazar."""
    (klasor / "uyeler.csv").write_text("uye_id,ad\nU01,Ayşe\nU02,\n", encoding="utf-8")
    (klasor / "kitaplar.csv").write_text("kitap_id,baslik,yazar\nK01,Kitap,Yazar\n", encoding="utf-8")
    (klasor / "odunc.csv").write_text(odunc, encoding="utf-8")


def test_bozuk_satirlar_atlanir(tmp_path: Path) -> None:
    """Hatalı tarih, boş alan, bilinmeyen üye ve gelecek tarih atlanır ve sayılır."""
    dosyalari_yaz(
        tmp_path,
        "uye_id,kitap_id,alis_tarihi\n"
        "U01,K01,2026-11-01\n"
        "U01,K01,2026-02-30\n"
        "U01,K01,\n"
        "U09,K01,2026-11-01\n"
        "U01,K01,2027-01-01\n",
    )
    veri = kutuphaneyi_yukle(tmp_path, BUGUN)
    assert len(veri.oduncler) == 1
    assert veri.atlanan == {"uyeler.csv": 1, "kitaplar.csv": 0, "odunc.csv": 4}
    assert veri.toplam_atlanan() == 5


def test_dosya_yoksa_veri_hatasi(tmp_path: Path) -> None:
    """Eksik dosya programı çökertmez, VeriHatasi fırlatılır."""
    with pytest.raises(VeriHatasi, match="bulunamadı"):
        kutuphaneyi_yukle(tmp_path, BUGUN)


def test_baslik_yanlissa_veri_hatasi(tmp_path: Path) -> None:
    """Başlık satırı beklenenden farklıysa VeriHatasi fırlatılır."""
    dosyalari_yaz(tmp_path, "uye,kitap,tarih\nU01,K01,2026-11-01\n")
    with pytest.raises(VeriHatasi, match="başlık"):
        kutuphaneyi_yukle(tmp_path, BUGUN)


def test_tekrar_eden_kayitlar_atlanir(tmp_path: Path) -> None:
    """Tekrar eden üye/kitap ID'si ve birebir aynı ödünç satırı atlanır, nedeni kaydedilir."""
    (tmp_path / "uyeler.csv").write_text("uye_id,ad\nU01,Ayşe\nU01,Başka\n", encoding="utf-8")
    (tmp_path / "kitaplar.csv").write_text(
        "kitap_id,baslik,yazar\nK01,A,X\nK01,B,Y\n", encoding="utf-8"
    )
    (tmp_path / "odunc.csv").write_text(
        "uye_id,kitap_id,alis_tarihi\nU01,K01,2026-11-01\nU01,K01,2026-11-01\n", encoding="utf-8"
    )
    veri = kutuphaneyi_yukle(tmp_path, BUGUN)
    assert veri.uyeler["U01"].ad == "Ayşe"
    assert veri.kitaplar["K01"].baslik == "A"
    assert len(veri.oduncler) == 1
    assert [(h.dosya, h.satir_no) for h in veri.hatalar] == [
        ("uyeler.csv", 3), ("kitaplar.csv", 3), ("odunc.csv", 3)
    ]
    assert all("tekrar" in h.neden for h in veri.hatalar)


def test_atlanan_satir_nedeni(tmp_path: Path) -> None:
    """Her atlanan ödünç satırı için satır numarası ve anlaşılır neden tutulur."""
    dosyalari_yaz(tmp_path, "uye_id,kitap_id,alis_tarihi\nU01,K01,dun\nU09,K01,2026-11-01\n")
    nedenler = [str(h) for h in kutuphaneyi_yukle(tmp_path, BUGUN).hatalar if h.dosya == "odunc.csv"]
    assert nedenler == [
        "odunc.csv satır 2: hatalı tarih 'dun' (YYYY-AA-GG olmalı)",
        "odunc.csv satır 3: bilinmeyen üye 'U09'",
    ]


def test_klasor_yoksa_veri_hatasi(tmp_path: Path) -> None:
    """Veri klasörü hiç yoksa VeriHatasi fırlatılır."""
    with pytest.raises(VeriHatasi, match="klasörü"):
        kutuphaneyi_yukle(tmp_path / "yok", BUGUN)
