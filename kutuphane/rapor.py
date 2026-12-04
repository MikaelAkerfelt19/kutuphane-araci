"""Rapor katmanı: verileri özetler, metin ve JSON rapor üretir.

Hazırlama ve biçimlendirme fonksiyonları saftır (değer döndürür); dosyaya
yazan tek fonksiyon `json_yaz`'dır. Ekrana basma işi cli/menu katmanındadır.
"""

import json
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

from kutuphane.cekirdek import GUN_LIMITI, toplam_ceza
from kutuphane.model import Odunc
from kutuphane.veri import KutuphaneVerisi


@dataclass(frozen=True)
class GecikmeSatiri:
    """Raporda gösterilen tek bir gecikmiş ödünç."""

    uye_id: str
    uye_ad: str
    kitap: str
    alis_tarihi: date
    gecikme_gunu: int
    ceza: Decimal


def gecikenler(veri: KutuphaneVerisi, bugun: date) -> list[GecikmeSatiri]:
    """Gecikmiş ödünçleri, en çok gecikenden aza doğru sıralı döndürür."""
    satirlar = [
        GecikmeSatiri(
            uye_id=o.uye_id,
            uye_ad=veri.uyeler[o.uye_id].ad,
            kitap=str(veri.kitaplar[o.kitap_id]),
            alis_tarihi=o.alis_tarihi,
            gecikme_gunu=o.gecikme(bugun),
            ceza=o.ceza(bugun),
        )
        for o in veri.oduncler
        if o.gecikmis_mi(bugun)
    ]
    return sorted(satirlar, key=lambda s: (-s.gecikme_gunu, s.uye_id))


def uye_odunc_listesi(veri: KutuphaneVerisi, uye_id: str) -> list[Odunc]:
    """Bir üyenin tüm ödünç kayıtlarını döndürür."""
    return [o for o in veri.oduncler if o.uye_id == uye_id]


def uye_cezasi(veri: KutuphaneVerisi, uye_id: str, bugun: date) -> Decimal:
    """Bir üyenin tüm ödünçlerinden doğan toplam cezayı döndürür.

    Üye kayıtlı değilse KeyError fırlatır.
    """
    if uye_id not in veri.uyeler:
        raise KeyError(uye_id)
    return toplam_ceza([o.ceza(bugun) for o in uye_odunc_listesi(veri, uye_id)])


def en_cok_geciken_uye(veri: KutuphaneVerisi, bugun: date) -> tuple[str, int] | None:
    """Toplam gecikme günü en yüksek üyeyi (uye_id, toplam gün) olarak döndürür.

    Hiç gecikme yoksa None döndürür. Eşitlikte uye_id'si küçük olan seçilir.
    """
    toplamlar: dict[str, int] = {}
    for odunc in veri.oduncler:
        gun = odunc.gecikme(bugun)
        if gun > 0:
            toplamlar[odunc.uye_id] = toplamlar.get(odunc.uye_id, 0) + gun
    if not toplamlar:
        return None
    return min(toplamlar.items(), key=lambda kv: (-kv[1], kv[0]))


def gecikenler_metni(satirlar: list[GecikmeSatiri]) -> str:
    """Gecikenler listesini tablo biçiminde metne çevirir."""
    if not satirlar:
        return "Gecikmiş ödünç yok."
    baslik = f"{'Üye':<4} {'Ad':<16} {'Kitap':<45} {'Alış':<10} {'Gün':>4} {'Ceza (TL)':>10}"
    cizgi = "-" * len(baslik)
    govde = [
        f"{s.uye_id:<4} {s.uye_ad:<16} {s.kitap[:45]:<45} {s.alis_tarihi.isoformat():<10} "
        f"{s.gecikme_gunu:>4} {s.ceza:>10}"
        for s in satirlar
    ]
    toplam = toplam_ceza([s.ceza for s in satirlar])
    return "\n".join([baslik, cizgi, *govde, cizgi, f"Toplam ceza: {toplam} TL"])


def uye_cezasi_metni(veri: KutuphaneVerisi, uye_id: str, bugun: date) -> str:
    """Bir üyenin ödünç ve ceza dökümünü metin olarak döndürür."""
    uye = veri.uyeler[uye_id]
    satirlar = [f"{uye} — ödünç sayısı: {len(uye_odunc_listesi(veri, uye_id))}"]
    for o in uye_odunc_listesi(veri, uye_id):
        satirlar.append(
            f"  {veri.kitaplar[o.kitap_id]}: {o.gecikme(bugun)} gün gecikme, {o.ceza(bugun)} TL"
        )
    satirlar.append(f"Toplam ceza: {uye_cezasi(veri, uye_id, bugun)} TL")
    return "\n".join(satirlar)


def en_cok_geciken_metni(veri: KutuphaneVerisi, bugun: date) -> str:
    """En çok geciken üyeyi tek satırlık metin olarak döndürür."""
    sonuc = en_cok_geciken_uye(veri, bugun)
    if sonuc is None:
        return "Geciken üye yok."
    return f"En çok geciken: {veri.uyeler[sonuc[0]]} — toplam {sonuc[1]} gün"


def rapor_sozlugu(veri: KutuphaneVerisi, bugun: date) -> dict[str, Any]:
    """JSON'a yazılacak rapor sözlüğünü hazırlar. Para değerleri metin ('12.50') olarak tutulur."""
    liste = gecikenler(veri, bugun)
    en_cok = en_cok_geciken_uye(veri, bugun)
    return {
        "tarih": bugun.isoformat(),
        "gun_limiti": GUN_LIMITI,
        "ozet": {
            "uye_sayisi": len(veri.uyeler),
            "kitap_sayisi": len(veri.kitaplar),
            "odunc_sayisi": len(veri.oduncler),
            "geciken_sayisi": len(liste),
            "toplam_ceza_tl": str(toplam_ceza([s.ceza for s in liste])),
            "atlanan_satir": veri.atlanan,
        },
        "en_cok_geciken_uye": (
            {"uye_id": en_cok[0], "ad": veri.uyeler[en_cok[0]].ad, "toplam_gecikme_gunu": en_cok[1]}
            if en_cok
            else None
        ),
        "gecikenler": [
            {
                "uye_id": s.uye_id,
                "uye_ad": s.uye_ad,
                "kitap": s.kitap,
                "alis_tarihi": s.alis_tarihi.isoformat(),
                "gecikme_gunu": s.gecikme_gunu,
                "ceza_tl": str(s.ceza),
            }
            for s in liste
        ],
        "uye_cezalari": {
            uye_id: str(uye_cezasi(veri, uye_id, bugun)) for uye_id in sorted(veri.uyeler)
        },
    }


def json_yaz(rapor: dict[str, Any], yol: Path) -> None:
    """Rapor sözlüğünü UTF-8 JSON dosyasına yazar."""
    with yol.open("w", encoding="utf-8") as dosya:
        json.dump(rapor, dosya, ensure_ascii=False, indent=2)
