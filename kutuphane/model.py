"""Model katmanı: Uye, Kitap ve Odunc sınıfları."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from kutuphane.cekirdek import ceza_hesapla, gecikme_gunu


@dataclass(frozen=True)
class Uye:
    """Kütüphane üyesi."""

    uye_id: str
    ad: str

    def __str__(self) -> str:
        """Üyeyi 'U01 - Ayşe Yılmaz' biçiminde gösterir."""
        return f"{self.uye_id} - {self.ad}"


@dataclass(frozen=True)
class Kitap:
    """Kütüphanedeki bir kitap."""

    kitap_id: str
    baslik: str
    yazar: str

    def __str__(self) -> str:
        """Kitabı 'Başlık (Yazar)' biçiminde gösterir."""
        return f"{self.baslik} ({self.yazar})"


@dataclass(frozen=True)
class Odunc:
    """Bir üyenin bir kitabı ödünç alma kaydı."""

    uye_id: str
    kitap_id: str
    alis_tarihi: date

    def gecikme(self, bugun: date, gun_limiti: int = 14) -> int:
        """Bu ödüncün `bugun` itibarıyla gecikme gün sayısını döndürür."""
        return gecikme_gunu(self.alis_tarihi, bugun, gun_limiti)

    def ceza(self, bugun: date, gun_limiti: int = 14) -> Decimal:
        """Bu ödüncün `bugun` itibarıyla TL cinsinden cezasını döndürür."""
        return ceza_hesapla(self.gecikme(bugun, gun_limiti))

    def gecikmis_mi(self, bugun: date, gun_limiti: int = 14) -> bool:
        """Ödünç süresi aşılmışsa True döndürür."""
        return self.gecikme(bugun, gun_limiti) > 0
