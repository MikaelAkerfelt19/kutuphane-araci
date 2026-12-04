"""Çekirdek saf fonksiyonların testleri."""

from datetime import date
from decimal import Decimal

import pytest

from kutuphane.cekirdek import ceza_hesapla, gecikme_gunu, toplam_ceza

BUGUN = date(2026, 12, 4)


@pytest.mark.parametrize(
    ("alis", "beklenen"),
    [
        (date(2026, 12, 4), 0),   # bugün alındı
        (date(2026, 11, 20), 0),  # tam 14 gün: henüz gecikme yok
        (date(2026, 11, 19), 1),  # 15 gün: 1 gün gecikme
        (date(2026, 11, 1), 19),  # 33 gün: 19 gün gecikme
    ],
)
def test_gecikme_gunu(alis: date, beklenen: int) -> None:
    """Gecikme formülü sınır durumlarında doğru sonuç verir."""
    assert gecikme_gunu(alis, BUGUN) == beklenen


@pytest.mark.parametrize(
    ("gecikme", "beklenen"),
    [
        (0, Decimal("0.00")),
        (1, Decimal("2.50")),
        (3, Decimal("7.50")),
        (19, Decimal("47.50")),
    ],
)
def test_ceza_hesapla(gecikme: int, beklenen: Decimal) -> None:
    """Ceza gecikme × 2.50 TL ve Decimal tipindedir."""
    sonuc = ceza_hesapla(gecikme)
    assert sonuc == beklenen
    assert isinstance(sonuc, Decimal)
    assert sonuc.as_tuple().exponent == -2


def test_gelecek_tarih_hata_verir() -> None:
    """Alış tarihi bugünden sonraysa ValueError fırlatılır."""
    with pytest.raises(ValueError):
        gecikme_gunu(date(2026, 12, 10), BUGUN)


def test_negatif_gecikme_hata_verir() -> None:
    """Negatif gecikme günüyle ceza hesaplanamaz."""
    with pytest.raises(ValueError):
        ceza_hesapla(-1)


def test_toplam_ceza() -> None:
    """Toplam ceza Decimal olarak kuruşu kuruşuna toplanır."""
    assert toplam_ceza([Decimal("2.50"), Decimal("7.50")]) == Decimal("10.00")
    assert toplam_ceza([]) == Decimal("0.00")
