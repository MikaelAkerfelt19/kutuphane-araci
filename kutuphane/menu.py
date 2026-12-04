"""Menü katmanı: kullanıcıya seç → işlem → tekrar döngüsü sunar."""

from collections.abc import Callable
from datetime import date
from pathlib import Path

from kutuphane import rapor
from kutuphane.veri import KutuphaneVerisi

MENU_METNI = """
===== KÜTÜPHANE YÖNETİM ARACI =====
1) Gecikenleri listele
2) Üye cezası sorgula
3) JSON rapor yaz
4) En çok geciken üye
0) Çıkış"""


def menuyu_calistir(
    veri: KutuphaneVerisi,
    bugun: date,
    girdi: Callable[[str], str] = input,
    yaz: Callable[[str], None] = print,
) -> None:
    """Kullanıcı '0' seçene kadar menüyü gösterir ve seçilen işlemi yapar.

    `girdi` ve `yaz` parametreleri testte sahte giriş/çıkış verebilmek içindir.
    """
    while True:
        yaz(MENU_METNI)
        try:
            secim = girdi("Seçiminiz: ").strip()
        except (EOFError, KeyboardInterrupt):
            yaz("\nÇıkılıyor.")
            return

        if secim == "0":
            yaz("Güle güle!")
            return
        if secim == "1":
            yaz(rapor.gecikenler_metni(rapor.gecikenler(veri, bugun)))
        elif secim == "2":
            uye_id = girdi("Üye ID (ör. U01): ").strip().upper()
            if uye_id in veri.uyeler:
                yaz(rapor.uye_cezasi_metni(veri, uye_id, bugun))
            else:
                yaz(f"Hata: '{uye_id}' adlı üye bulunamadı.")
        elif secim == "3":
            dosya_adi = girdi("Dosya adı [rapor.json]: ").strip() or "rapor.json"
            try:
                rapor.json_yaz(rapor.rapor_sozlugu(veri, bugun), Path(dosya_adi))
                yaz(f"Rapor yazıldı: {dosya_adi}")
            except OSError as hata:
                yaz(f"Hata: rapor yazılamadı ({hata}).")
        elif secim == "4":
            yaz(rapor.en_cok_geciken_metni(veri, bugun))
        else:
            yaz("Geçersiz seçim, lütfen 0-4 arasında bir sayı girin.")
