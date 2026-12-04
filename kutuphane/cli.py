"""Komut satırı katmanı: argparse ile komutları okur ve ilgili işlemi çalıştırır."""

import argparse
import sys
from datetime import date
from pathlib import Path

from kutuphane import rapor
from kutuphane.menu import menuyu_calistir
from kutuphane.veri import VeriHatasi, kutuphaneyi_yukle

VARSAYILAN_VERI = Path(__file__).resolve().parent.parent / "data"


def tarih_cevir(metin: str) -> date:
    """--bugun argümanını YYYY-AA-GG biçiminden date'e çevirir."""
    try:
        return date.fromisoformat(metin)
    except ValueError as hata:
        raise argparse.ArgumentTypeError(f"Geçersiz tarih: '{metin}' (YYYY-AA-GG olmalı)") from hata


def ayristirici_olustur() -> argparse.ArgumentParser:
    """Komut satırı argümanlarını tanımlayan ayrıştırıcıyı döndürür."""
    ayristirici = argparse.ArgumentParser(
        prog="python -m kutuphane",
        description="Kütüphane Yönetim Aracı: gecikme ve ceza raporu. Argümansız çalışırsa menü açılır.",
    )
    islem = ayristirici.add_mutually_exclusive_group()
    islem.add_argument("--gecikenler", action="store_true", help="gecikmiş ödünçleri listele")
    islem.add_argument("--ceza", metavar="UYE_ID", help="bir üyenin toplam cezasını göster")
    islem.add_argument("--json", metavar="DOSYA", type=Path, help="raporu JSON dosyasına yaz")
    islem.add_argument(
        "--en-cok-geciken", action="store_true", help="toplam gecikmesi en fazla olan üyeyi göster"
    )
    ayristirici.add_argument(
        "--bugun", type=tarih_cevir, default=date.today(),
        help="hesaplamada kullanılacak tarih (varsayılan: bugün)",
    )
    ayristirici.add_argument(
        "--veri", type=Path, default=VARSAYILAN_VERI,
        help="uyeler.csv, kitaplar.csv ve odunc.csv dosyalarının klasörü",
    )
    return ayristirici


def main(argv: list[str] | None = None) -> int:
    """Programı çalıştırır; başarıda 0, hatada 1 döndürür."""
    args = ayristirici_olustur().parse_args(argv)

    try:
        veri = kutuphaneyi_yukle(args.veri, args.bugun)
    except VeriHatasi as hata:
        print(f"Hata: {hata}", file=sys.stderr)
        return 1

    for dosya_adi, sayi in veri.atlanan.items():
        if sayi:
            print(f"Uyarı: {dosya_adi} dosyasında {sayi} bozuk satır atlandı.", file=sys.stderr)

    if args.gecikenler:
        print(rapor.gecikenler_metni(rapor.gecikenler(veri, args.bugun)))
    elif args.ceza is not None:
        uye_id = args.ceza.strip().upper()
        if uye_id not in veri.uyeler:
            print(f"Hata: '{uye_id}' adlı üye bulunamadı.", file=sys.stderr)
            return 1
        print(rapor.uye_cezasi_metni(veri, uye_id, args.bugun))
    elif args.json is not None:
        try:
            rapor.json_yaz(rapor.rapor_sozlugu(veri, args.bugun), args.json)
        except OSError as hata:
            print(f"Hata: rapor yazılamadı ({hata}).", file=sys.stderr)
            return 1
        print(f"Rapor yazıldı: {args.json}")
    elif args.en_cok_geciken:
        print(rapor.en_cok_geciken_metni(veri, args.bugun))
    else:
        menuyu_calistir(veri, args.bugun)
    return 0
