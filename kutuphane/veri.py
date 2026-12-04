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


@dataclass(frozen=True)
class SatirHatasi:
    """Atlanan bir CSV satırı: hangi dosya, kaçıncı satır ve neden."""

    dosya: str
    satir_no: int
    neden: str

    def __str__(self) -> str:
        """'odunc.csv satır 9: hatalı tarih' biçiminde gösterir."""
        return f"{self.dosya} satır {self.satir_no}: {self.neden}"


@dataclass
class KutuphaneVerisi:
    """Okunmuş ve temizlenmiş tüm kayıtlar ile atlanan satır sayıları."""

    uyeler: dict[str, Uye] = field(default_factory=dict)
    kitaplar: dict[str, Kitap] = field(default_factory=dict)
    oduncler: list[Odunc] = field(default_factory=list)
    atlanan: dict[str, int] = field(default_factory=dict)
    hatalar: list[SatirHatasi] = field(default_factory=list)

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


def uyeleri_cevir(
    satirlar: list[dict[str, str]], dosya: str = "uyeler.csv"
) -> tuple[dict[str, Uye], list[SatirHatasi]]:
    """Satırları Uye nesnelerine çevirir; (üyeler, atlanan satırlar) döndürür.

    Boş alanlı veya daha önce görülmüş üye ID'li satır atlanır (ilk kayıt korunur).
    """
    uyeler: dict[str, Uye] = {}
    hatalar: list[SatirHatasi] = []
    for no, satir in enumerate(satirlar, start=2):
        try:
            uye_id, ad = temiz_alanlar(satir, UYE_BASLIK)
            if uye_id in uyeler:
                raise ValueError(f"'{uye_id}' üye ID'si tekrar ediyor")
        except ValueError as hata:
            hatalar.append(SatirHatasi(dosya, no, str(hata)))
            continue
        uyeler[uye_id] = Uye(uye_id, ad)
    return uyeler, hatalar


def kitaplari_cevir(
    satirlar: list[dict[str, str]], dosya: str = "kitaplar.csv"
) -> tuple[dict[str, Kitap], list[SatirHatasi]]:
    """Satırları Kitap nesnelerine çevirir; (kitaplar, atlanan satırlar) döndürür.

    Boş alanlı veya daha önce görülmüş kitap ID'li satır atlanır (ilk kayıt korunur).
    """
    kitaplar: dict[str, Kitap] = {}
    hatalar: list[SatirHatasi] = []
    for no, satir in enumerate(satirlar, start=2):
        try:
            kitap_id, baslik, yazar = temiz_alanlar(satir, KITAP_BASLIK)
            if kitap_id in kitaplar:
                raise ValueError(f"'{kitap_id}' kitap ID'si tekrar ediyor")
        except ValueError as hata:
            hatalar.append(SatirHatasi(dosya, no, str(hata)))
            continue
        kitaplar[kitap_id] = Kitap(kitap_id, baslik, yazar)
    return kitaplar, hatalar


def odunc_satirini_dogrula(
    satir: dict[str, str],
    uyeler: dict[str, Uye],
    kitaplar: dict[str, Kitap],
    bugun: date,
) -> Odunc:
    """Tek bir ödünç satırını doğrulayıp Odunc döndürür; sorun varsa nedeniyle ValueError fırlatır."""
    uye_id, kitap_id, tarih_metni = temiz_alanlar(satir, ODUNC_BASLIK)
    try:
        alis = date.fromisoformat(tarih_metni)
    except ValueError:
        raise ValueError(f"hatalı tarih '{tarih_metni}' (YYYY-AA-GG olmalı)") from None
    if alis > bugun:
        raise ValueError(f"alış tarihi ({alis}) bugünden ({bugun}) sonra")
    if uye_id not in uyeler:
        raise ValueError(f"bilinmeyen üye '{uye_id}'")
    if kitap_id not in kitaplar:
        raise ValueError(f"bilinmeyen kitap '{kitap_id}'")
    return Odunc(uye_id, kitap_id, alis)


def oduncleri_cevir(
    satirlar: list[dict[str, str]],
    uyeler: dict[str, Uye],
    kitaplar: dict[str, Kitap],
    bugun: date,
    dosya: str = "odunc.csv",
) -> tuple[list[Odunc], list[SatirHatasi]]:
    """Satırları Odunc nesnelerine çevirir; (ödünçler, atlanan satırlar) döndürür.

    Boş alan, hatalı tarih, gelecekteki tarih, bilinmeyen üye/kitap veya birebir
    tekrar eden kayıt içeren satır atlanır.
    """
    oduncler: list[Odunc] = []
    gorulen: set[Odunc] = set()
    hatalar: list[SatirHatasi] = []
    for no, satir in enumerate(satirlar, start=2):
        try:
            odunc = odunc_satirini_dogrula(satir, uyeler, kitaplar, bugun)
            if odunc in gorulen:
                raise ValueError("aynı ödünç kaydı tekrar ediyor")
        except ValueError as hata:
            hatalar.append(SatirHatasi(dosya, no, str(hata)))
            continue
        gorulen.add(odunc)
        oduncler.append(odunc)
    return oduncler, hatalar


def kutuphaneyi_yukle(klasor: Path, bugun: date) -> KutuphaneVerisi:
    """Klasördeki uyeler.csv, kitaplar.csv ve odunc.csv dosyalarını okuyup birleştirir."""
    if not klasor.is_dir():
        raise VeriHatasi(f"Veri klasörü bulunamadı: {klasor}")
    uyeler, uye_hata = uyeleri_cevir(satirlari_oku(klasor / "uyeler.csv", UYE_BASLIK))
    kitaplar, kitap_hata = kitaplari_cevir(satirlari_oku(klasor / "kitaplar.csv", KITAP_BASLIK))
    oduncler, odunc_hata = oduncleri_cevir(
        satirlari_oku(klasor / "odunc.csv", ODUNC_BASLIK), uyeler, kitaplar, bugun
    )
    return KutuphaneVerisi(
        uyeler=uyeler,
        kitaplar=kitaplar,
        oduncler=oduncler,
        atlanan={
            "uyeler.csv": len(uye_hata),
            "kitaplar.csv": len(kitap_hata),
            "odunc.csv": len(odunc_hata),
        },
        hatalar=[*uye_hata, *kitap_hata, *odunc_hata],
    )
