"""CLI ve menü testleri: örnek veriyle uçtan uca çalıştırma."""

from datetime import date
from pathlib import Path

import pytest

from kutuphane.cli import VARSAYILAN_VERI, main
from kutuphane.menu import menuyu_calistir
from kutuphane.veri import kutuphaneyi_yukle

BUGUN = "2026-12-04"


def test_ceza_komutu(capsys: pytest.CaptureFixture[str]) -> None:
    """--ceza U01 örnek veride U01'in toplam cezasını yazar."""
    assert main(["--ceza", "U01", "--bugun", BUGUN]) == 0
    assert "Toplam ceza: 47.50 TL" in capsys.readouterr().out


def test_bilinmeyen_uye_cikis_kodu_1(capsys: pytest.CaptureFixture[str]) -> None:
    """Bilinmeyen üye için program çökmez, 1 ile çıkar."""
    assert main(["--ceza", "U99", "--bugun", BUGUN]) == 1
    assert "bulunamadı" in capsys.readouterr().err


def test_eksik_klasor_cikis_kodu_1(tmp_path: Path) -> None:
    """Veri klasöründe dosya yoksa anlamlı hata ile 1 döner."""
    assert main(["--gecikenler", "--veri", str(tmp_path)]) == 1


def test_menu_secim_dongusu() -> None:
    """Menü seçimleri sırayla işler ve '0' ile çıkar."""
    veri = kutuphaneyi_yukle(VARSAYILAN_VERI, date.fromisoformat(BUGUN))
    girdiler = iter(["1", "2", "u02", "9", "0"])
    ciktilar: list[str] = []
    menuyu_calistir(veri, date.fromisoformat(BUGUN), lambda _: next(girdiler), ciktilar.append)
    metin = "\n".join(ciktilar)
    assert "Toplam ceza" in metin
    assert "Mehmet Demir" in metin
    assert "Geçersiz seçim" in metin
    assert ciktilar[-1] == "Güle güle!"


@pytest.mark.parametrize(
    ("komut", "beklenen"),
    [
        ("--uyeler", "Toplam üye: 5"),
        ("--kitaplar", "Toplam kitap: 7"),
        ("--oduncler", "Toplam ödünç: 7"),
        ("--ozet", "bilinmeyen üye 'U99'"),
    ],
)
def test_yeni_komutlar(komut: str, beklenen: str, capsys: pytest.CaptureFixture[str]) -> None:
    """Listeleme ve özet komutları çalışır."""
    assert main([komut, "--bugun", BUGUN]) == 0
    assert beklenen in capsys.readouterr().out


def test_json_uzerine_yazma_onayi(tmp_path: Path) -> None:
    """Var olan dosyaya --uzerine-yaz olmadan yazılmaz."""
    hedef = tmp_path / "rapor.json"
    assert main(["--json", str(tmp_path / "rapor"), "--bugun", BUGUN]) == 0
    assert hedef.exists()
    assert main(["--json", str(hedef), "--bugun", BUGUN]) == 1
    assert main(["--json", str(hedef), "--uzerine-yaz", "--bugun", BUGUN]) == 0


def test_menu_yeni_secenekler(tmp_path: Path) -> None:
    """Menü listeleme seçeneklerini gösterir; boş ID ve var olan dosya kontrol edilir."""
    veri = kutuphaneyi_yukle(VARSAYILAN_VERI, date.fromisoformat(BUGUN))
    hedef = tmp_path / "r.json"
    hedef.write_text("{}", encoding="utf-8")
    girdiler = iter(["3", "4", "5", "7", "2", "", "8", str(hedef), "h", "0"])
    ciktilar: list[str] = []
    menuyu_calistir(veri, date.fromisoformat(BUGUN), lambda _: next(girdiler), ciktilar.append)
    metin = "\n".join(ciktilar)
    for parca in ("Toplam üye", "Toplam kitap", "Toplam ödünç", "Atlanan bozuk satır",
                  "boş olamaz", "İptal edildi"):
        assert parca in metin
    assert hedef.read_text(encoding="utf-8") == "{}"
