"""Çekirdek katman: gecikme ve ceza hesabı yapan saf fonksiyonlar.

Bu modül dosya okumaz, ekrana basmaz; sadece girdi alıp sonuç döndürür.
"""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal

GUN_LIMITI: int = 14
GUNLUK_CEZA: Decimal = Decimal("2.50")
KURUS: Decimal = Decimal("0.01")


def gecikme_gunu(alis_tarihi: date, bugun: date, gun_limiti: int = GUN_LIMITI) -> int:
    """Gecikme gününü hesaplar: max(0, (bugun - alis) - limit).

    Alış tarihi bugünden sonraysa veya limit negatifse ValueError fırlatır.
    """
    if gun_limiti < 0:
        raise ValueError("Gün limiti negatif olamaz.")
    if alis_tarihi > bugun:
        raise ValueError(f"Alış tarihi ({alis_tarihi}) bugünden ({bugun}) sonra olamaz.")
    return max(0, (bugun - alis_tarihi).days - gun_limiti)


def ceza_hesapla(gecikme: int, gunluk_ceza: Decimal = GUNLUK_CEZA) -> Decimal:
    """Gecikme günü × günlük ceza; Decimal olarak 2 ondalığa yuvarlanır."""
    if gecikme < 0:
        raise ValueError("Gecikme günü negatif olamaz.")
    return (Decimal(gecikme) * gunluk_ceza).quantize(KURUS, rounding=ROUND_HALF_UP)


def toplam_ceza(cezalar: list[Decimal]) -> Decimal:
    """Ceza listesinin toplamını 2 ondalıklı Decimal olarak döndürür."""
    return sum(cezalar, Decimal("0.00")).quantize(KURUS, rounding=ROUND_HALF_UP)
