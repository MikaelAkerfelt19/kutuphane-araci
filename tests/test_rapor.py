"""Rapor katmanı testleri: gecikenler, üye cezası, en çok geciken üye, JSON."""

import json
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from kutuphane import rapor
from kutuphane.model import Kitap, Odunc, Uye
from kutuphane.veri import KutuphaneVerisi

BUGUN = date(2026, 12, 4)


@pytest.fixture
def veri() -> KutuphaneVerisi:
    """Üç üyeli, elle kurulmuş küçük bir kütüphane."""
    return KutuphaneVerisi(
        uyeler={u.uye_id: u for u in [Uye("U01", "Ayşe"), Uye("U02", "Mehmet"), Uye("U03", "Zeynep")]},
        kitaplar={"K01": Kitap("K01", "A", "X"), "K02": Kitap("K02", "B", "Y")},
        oduncler=[
            Odunc("U01", "K01", date(2026, 11, 1)),   # 19 gün gecikme
            Odunc("U01", "K02", date(2026, 11, 15)),  # 5 gün gecikme
            Odunc("U02", "K01", date(2026, 11, 10)),  # 10 gün gecikme
            Odunc("U03", "K02", date(2026, 12, 1)),   # gecikme yok
        ],
    )


def test_gecikenler_sirali(veri: KutuphaneVerisi) -> None:
    """Gecikenler en çok gecikenden aza sıralanır, gecikmeyen listelenmez."""
    liste = rapor.gecikenler(veri, BUGUN)
    assert [s.gecikme_gunu for s in liste] == [19, 10, 5]


def test_uye_cezasi(veri: KutuphaneVerisi) -> None:
    """Üyenin cezası tüm ödünçlerinin toplamıdır: (19 + 5) × 2.50."""
    assert rapor.uye_cezasi(veri, "U01", BUGUN) == Decimal("60.00")
    assert rapor.uye_cezasi(veri, "U03", BUGUN) == Decimal("0.00")


def test_bilinmeyen_uye_hata_verir(veri: KutuphaneVerisi) -> None:
    """Kayıtlı olmayan üye için KeyError fırlatılır."""
    with pytest.raises(KeyError):
        rapor.uye_cezasi(veri, "U99", BUGUN)


def test_en_cok_geciken_uye(veri: KutuphaneVerisi) -> None:
    """Serbest ek: toplam gecikmesi en fazla olan üye bulunur."""
    assert rapor.en_cok_geciken_uye(veri, BUGUN) == ("U01", 24)


def test_en_cok_geciken_yoksa_none() -> None:
    """Hiç gecikme yoksa None döner."""
    assert rapor.en_cok_geciken_uye(KutuphaneVerisi(), BUGUN) is None


def test_json_yaz(veri: KutuphaneVerisi, tmp_path: Path) -> None:
    """JSON raporu okunabilir ve para değerleri metin olarak saklanır."""
    yol = tmp_path / "rapor.json"
    rapor.json_yaz(rapor.rapor_sozlugu(veri, BUGUN), yol)
    icerik = json.loads(yol.read_text(encoding="utf-8"))
    assert icerik["ozet"]["toplam_ceza_tl"] == "85.00"
    assert icerik["en_cok_geciken_uye"]["uye_id"] == "U01"
    assert icerik["uye_cezalari"]["U02"] == "25.00"


def test_listeleme_metinleri(veri: KutuphaneVerisi) -> None:
    """Üye, kitap ve ödünç listeleri tüm kayıtları gösterir."""
    assert "Toplam üye: 3" in rapor.uyeler_metni(veri, BUGUN)
    kitaplar = rapor.kitaplar_metni(veri)
    assert "ödünçte: U01, U02" in kitaplar
    assert "Toplam kitap: 2" in kitaplar
    assert "Toplam ödünç: 4 (geciken: 3, süresi içinde: 1)" in rapor.oduncler_metni(veri, BUGUN)


def test_veri_ozeti(veri: KutuphaneVerisi) -> None:
    """Veri özeti kayıt sayılarını gösterir."""
    assert "Üye: 3  Kitap: 2  Ödünç: 4" in rapor.veri_ozeti_metni(veri)


@pytest.mark.parametrize(("girdi", "beklenen"), [("", "rapor.json"), ("ozet", "ozet.json"), ("a.JSON", "a.JSON")])
def test_json_yolu_hazirla(girdi: str, beklenen: str, tmp_path: Path) -> None:
    """Göreli ad rapor klasörüne yerleşir; boş ad varsayılana, uzantısız ad .json'a tamamlanır."""
    assert rapor.json_yolu_hazirla(girdi, klasor=tmp_path) == (tmp_path / beklenen).resolve()


def test_varsayilan_rapor_klasoru() -> None:
    """Klasör verilmezse raporlar proje içindeki raporlar/ klasörüne gider."""
    assert rapor.json_yolu_hazirla("x").parent == rapor.RAPOR_KLASORU


def test_json_yaz_klasoru_olusturur(veri: KutuphaneVerisi, tmp_path: Path) -> None:
    """Rapor klasörü yoksa json_yaz onu oluşturur."""
    yol = rapor.json_yolu_hazirla("aralik", klasor=tmp_path / "raporlar")
    rapor.json_yaz(rapor.rapor_sozlugu(veri, BUGUN), yol)
    assert yol.is_file() and yol.parent.name == "raporlar"


def test_tam_yol_klasoru_yoksa_hata(tmp_path: Path) -> None:
    """Tam yol verilmiş ve klasörü yoksa hata verilir."""
    with pytest.raises(ValueError, match="Klasör bulunamadı"):
        rapor.json_yolu_hazirla(str(tmp_path / "yok" / "r.json"))


def test_json_yolu_hatali_uzanti() -> None:
    """.json dışındaki uzantı reddedilir."""
    with pytest.raises(ValueError, match="uzantı"):
        rapor.json_yolu_hazirla("rapor.txt")
