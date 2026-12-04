"""Menü katmanı: kullanıcıya seç → işlem → tekrar döngüsü sunar."""

from collections.abc import Callable
from datetime import date

from kutuphane import rapor
from kutuphane.veri import KutuphaneVerisi

MENU_METNI = """
===== KÜTÜPHANE YÖNETİM ARACI =====
1) Gecikenleri listele
2) Üye cezası sorgula
3) Üyeleri listele
4) Kitapları listele
5) Tüm ödünçleri listele
6) En çok geciken üye
7) Veri özeti ve atlanan satırlar
8) JSON rapor yaz
0) Çıkış"""

Girdi = Callable[[str], str]
Yaz = Callable[[str], None]


def uye_sor(veri: KutuphaneVerisi, girdi: Girdi, yaz: Yaz) -> str | None:
    """Üye ID'si ister; geçerliyse büyük harfe çevrilmiş ID'yi, değilse None döndürür."""
    uye_id = girdi("Üye ID (ör. U01): ").strip().upper()
    if not uye_id:
        yaz("Hata: üye ID boş olamaz.")
        return None
    if uye_id not in veri.uyeler:
        yaz(f"Hata: '{uye_id}' adlı üye bulunamadı.")
        yaz(f"Kayıtlı üyeler: {', '.join(sorted(veri.uyeler)) or '(yok)'}")
        return None
    return uye_id


def json_rapor_yaz(veri: KutuphaneVerisi, bugun: date, girdi: Girdi, yaz: Yaz) -> None:
    """Dosya adı ister, kontrol eder, gerekirse üzerine yazma onayı alır ve raporu yazar."""
    try:
        yol = rapor.json_yolu_hazirla(girdi("Dosya adı [rapor.json] (raporlar/ klasörüne kaydedilir): "))
    except ValueError as hata:
        yaz(f"Hata: {hata}")
        return
    if yol.exists():
        cevap = girdi(f"'{yol}' zaten var. Üzerine yazılsın mı? (e/h): ").strip().lower()
        if cevap not in ("e", "evet"):
            yaz("İptal edildi, dosya değiştirilmedi.")
            return
    try:
        rapor.json_yaz(rapor.rapor_sozlugu(veri, bugun), yol)
    except OSError as hata:
        yaz(f"Hata: rapor yazılamadı ({hata}).")
        return
    yaz(f"Rapor yazıldı: {yol}")


def menuyu_calistir(
    veri: KutuphaneVerisi,
    bugun: date,
    girdi: Girdi = input,
    yaz: Yaz = print,
) -> None:
    """Kullanıcı '0' seçene kadar menüyü gösterir ve seçilen işlemi yapar.

    `girdi` ve `yaz` parametreleri testte sahte giriş/çıkış verebilmek içindir.
    """
    islemler: dict[str, Callable[[], None]] = {
        "1": lambda: yaz(rapor.gecikenler_metni(rapor.gecikenler(veri, bugun))),
        "3": lambda: yaz(rapor.uyeler_metni(veri, bugun)),
        "4": lambda: yaz(rapor.kitaplar_metni(veri)),
        "5": lambda: yaz(rapor.oduncler_metni(veri, bugun)),
        "6": lambda: yaz(rapor.en_cok_geciken_metni(veri, bugun)),
        "7": lambda: yaz(rapor.veri_ozeti_metni(veri)),
        "8": lambda: json_rapor_yaz(veri, bugun, girdi, yaz),
    }
    yaz(f"Hesaplama tarihi: {bugun.isoformat()}")
    while True:
        yaz(MENU_METNI)
        try:
            secim = girdi("Seçiminiz: ").strip()
            if secim == "0":
                yaz("Güle güle!")
                return
            if secim == "2":
                uye_id = uye_sor(veri, girdi, yaz)
                if uye_id:
                    yaz(rapor.uye_cezasi_metni(veri, uye_id, bugun))
            elif secim in islemler:
                islemler[secim]()
            else:
                yaz("Geçersiz seçim, lütfen 0-8 arasında bir sayı girin.")
        except (EOFError, KeyboardInterrupt):
            yaz("\nÇıkılıyor.")
            return
