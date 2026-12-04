"""Veri katmanı: CSV dosyalarını okur, bozuk satırları temizler ve modele çevirir."""

import csv
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from kutuphane.model import Kitap, Odunc, Uye

UYE_BASLIK: list[str] = ["uye_id", "ad"]
KITAP_BASLIK: list[str] = ["kitap_id", "baslik", "yazar"]
ODUNC_BASLIK: list[str] = ["uye_id", "kitap_id", "alis_tarihi"]


class VeriHatasi(Exception):
    """Dosya yok, okunamıyor veya başlığı yanlış olduğunda fırlatılır."""


@dataclass
class KutuphaneVerisi:
    """Okunmuş ve temizlenmiş tüm kayıtlar ile atlanan satır sayıları."""

    uyeler: dict[str, Uye] = field(default_factory=dict)
    kitaplar: dict[str, Kitap] = field(default_factory=dict)
    oduncler: list[Odunc] = field(default_factory=list)
    atlanan: dict[str, int] = field(default_factory=dict)

    def toplam_atlanan(self) -> int:
        """Tüm dosyalarda atlanan bozuk satır sayısının toplamını döndürür."""
        return sum(self.atlanan.values())


def satirlari_oku(yol: Path, beklenen_baslik: list[str]) -> list[dict[str, str]]:
    """CSV dosyasını okuyup satırları sözlük listesi olarak döndürür.

    Dosya yoksa veya başlık beklenenden farklıysa VeriHatasi fırlatır.
    """
    try:
        with yol.open(encoding="utf-8-sig", newline="") as dosya:
            okuyucu = csv.DictReader(dosya)
            baslik = [b.strip() for b in (okuyucu.fieldnames or [])]
            if baslik != beklenen_baslik:
                raise VeriHatasi(
                    f"{yol.name}: başlık hatalı. Beklenen: {','.join(beklenen_baslik)} "
                    f"| Bulunan: {','.join(baslik) or '(boş)'}"
                )
            okuyucu.fieldnames = baslik
            return list(okuyucu)
    except FileNotFoundError as hata:
        raise VeriHatasi(f"Dosya bulunamadı: {yol}") from hata
    except (OSError, UnicodeDecodeError, csv.Error) as hata:
        raise VeriHatasi(f"{yol.name} okunamadı: {hata}") from hata


def temiz_alanlar(satir: dict[str, str], alanlar: list[str]) -> list[str]:
    """İstenen alanları kırpılmış olarak döndürür; eksik/boş alan varsa ValueError fırlatır."""
    degerler = []
    for alan in alanlar:
        deger = (satir.get(alan) or "").strip()
        if not deger:
            raise ValueError(f"'{alan}' alanı boş")
        degerler.append(deger)
    return degerler


def uyeleri_cevir(satirlar: list[dict[str, str]]) -> tuple[dict[str, Uye], int]:
    """Satırları Uye nesnelerine çevirir; (üyeler, atlanan sayısı) döndürür."""
    uyeler: dict[str, Uye] = {}
    atlanan = 0
    for satir in satirlar:
        try:
            uye_id, ad = temiz_alanlar(satir, UYE_BASLIK)
        except ValueError:
            atlanan += 1
            continue
        uyeler[uye_id] = Uye(uye_id, ad)
    return uyeler, atlanan


def kitaplari_cevir(satirlar: list[dict[str, str]]) -> tuple[dict[str, Kitap], int]:
    """Satırları Kitap nesnelerine çevirir; (kitaplar, atlanan sayısı) döndürür."""
    kitaplar: dict[str, Kitap] = {}
    atlanan = 0
    for satir in satirlar:
        try:
            kitap_id, baslik, yazar = temiz_alanlar(satir, KITAP_BASLIK)
        except ValueError:
            atlanan += 1
            continue
        kitaplar[kitap_id] = Kitap(kitap_id, baslik, yazar)
    return kitaplar, atlanan


def oduncleri_cevir(
    satirlar: list[dict[str, str]],
    uyeler: dict[str, Uye],
    kitaplar: dict[str, Kitap],
    bugun: date,
) -> tuple[list[Odunc], int]:
    """Satırları Odunc nesnelerine çevirir; (ödünçler, atlanan sayısı) döndürür.

    Boş alan, hatalı tarih, gelecekteki tarih veya bilinmeyen üye/kitap içeren satır atlanır.
    """
    oduncler: list[Odunc] = []
    atlanan = 0
    for satir in satirlar:
        try:
            uye_id, kitap_id, tarih_metni = temiz_alanlar(satir, ODUNC_BASLIK)
            alis = date.fromisoformat(tarih_metni)
            if alis > bugun or uye_id not in uyeler or kitap_id not in kitaplar:
                raise ValueError("geçersiz kayıt")
        except ValueError:
            atlanan += 1
            continue
        oduncler.append(Odunc(uye_id, kitap_id, alis))
    return oduncler, atlanan


def kutuphaneyi_yukle(klasor: Path, bugun: date) -> KutuphaneVerisi:
    """Klasördeki uyeler.csv, kitaplar.csv ve odunc.csv dosyalarını okuyup birleştirir."""
    uyeler, uye_atlanan = uyeleri_cevir(satirlari_oku(klasor / "uyeler.csv", UYE_BASLIK))
    kitaplar, kitap_atlanan = kitaplari_cevir(
        satirlari_oku(klasor / "kitaplar.csv", KITAP_BASLIK)
    )
    oduncler, odunc_atlanan = oduncleri_cevir(
        satirlari_oku(klasor / "odunc.csv", ODUNC_BASLIK), uyeler, kitaplar, bugun
    )
    return KutuphaneVerisi(
        uyeler=uyeler,
        kitaplar=kitaplar,
        oduncler=oduncler,
        atlanan={
            "uyeler.csv": uye_atlanan,
            "kitaplar.csv": kitap_atlanan,
            "odunc.csv": odunc_atlanan,
        },
    )
