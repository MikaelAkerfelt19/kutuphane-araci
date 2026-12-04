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

RAPOR_KLASORU: Path = Path(__file__).resolve().parent.parent / "raporlar"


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


def kitap_odunc_listesi(veri: KutuphaneVerisi, kitap_id: str) -> list[Odunc]:
    """Bir kitabın tüm ödünç kayıtlarını döndürür."""
    return [o for o in veri.oduncler if o.kitap_id == kitap_id]


def uyeler_metni(veri: KutuphaneVerisi, bugun: date) -> str:
    """Tüm üyeleri ödünç sayısı, geciken sayısı ve toplam cezasıyla tablo olarak döndürür."""
    if not veri.uyeler:
        return "Kayıtlı üye yok."
    baslik = f"{'Üye':<4} {'Ad':<20} {'Ödünç':>5} {'Geciken':>7} {'Ceza (TL)':>10}"
    cizgi = "-" * len(baslik)
    govde = []
    for uye_id in sorted(veri.uyeler):
        liste = uye_odunc_listesi(veri, uye_id)
        geciken = sum(1 for o in liste if o.gecikmis_mi(bugun))
        govde.append(
            f"{uye_id:<4} {veri.uyeler[uye_id].ad[:20]:<20} {len(liste):>5} {geciken:>7} "
            f"{uye_cezasi(veri, uye_id, bugun):>10}"
        )
    return "\n".join([baslik, cizgi, *govde, cizgi, f"Toplam üye: {len(veri.uyeler)}"])


def kitaplar_metni(veri: KutuphaneVerisi) -> str:
    """Tüm kitapları ve kimde ödünçte olduklarını tablo olarak döndürür."""
    if not veri.kitaplar:
        return "Kayıtlı kitap yok."
    baslik = f"{'Kitap':<5} {'Başlık (Yazar)':<50} Durum"
    cizgi = "-" * (len(baslik) + 15)
    govde = []
    oduncte = 0
    for kitap_id in sorted(veri.kitaplar):
        alanlar = sorted({o.uye_id for o in kitap_odunc_listesi(veri, kitap_id)})
        durum = f"ödünçte: {', '.join(alanlar)}" if alanlar else "rafta"
        oduncte += bool(alanlar)
        govde.append(f"{kitap_id:<5} {str(veri.kitaplar[kitap_id])[:50]:<50} {durum}")
    ozet = f"Toplam kitap: {len(veri.kitaplar)} (ödünçte: {oduncte}, rafta: {len(veri.kitaplar) - oduncte})"
    return "\n".join([baslik, cizgi, *govde, cizgi, ozet])


def oduncler_metni(veri: KutuphaneVerisi, bugun: date) -> str:
    """Tüm ödünç kayıtlarını (geciken ve gecikmeyen) alış tarihine göre sıralı döndürür."""
    if not veri.oduncler:
        return "Ödünç kaydı yok."
    baslik = (
        f"{'Üye':<4} {'Ad':<16} {'Kitap':<45} {'Alış':<10} {'Süre':>4} {'Gecikme':>7} "
        f"{'Ceza (TL)':>10}"
    )
    cizgi = "-" * len(baslik)
    govde = []
    for o in sorted(veri.oduncler, key=lambda o: (o.alis_tarihi, o.uye_id, o.kitap_id)):
        gecen = (bugun - o.alis_tarihi).days
        govde.append(
            f"{o.uye_id:<4} {veri.uyeler[o.uye_id].ad[:16]:<16} "
            f"{str(veri.kitaplar[o.kitap_id])[:45]:<45} {o.alis_tarihi.isoformat():<10} "
            f"{gecen:>4} {o.gecikme(bugun):>7} {o.ceza(bugun):>10}"
        )
    geciken = sum(1 for o in veri.oduncler if o.gecikmis_mi(bugun))
    return "\n".join(
        [baslik, cizgi, *govde, cizgi,
         f"Toplam ödünç: {len(veri.oduncler)} (geciken: {geciken}, süresi içinde: {len(veri.oduncler) - geciken})"]
    )


def veri_ozeti_metni(veri: KutuphaneVerisi) -> str:
    """Kayıt sayılarını ve atlanan bozuk satırları nedenleriyle birlikte döndürür."""
    satirlar = [
        f"Üye: {len(veri.uyeler)}  Kitap: {len(veri.kitaplar)}  Ödünç: {len(veri.oduncler)}",
        f"Atlanan bozuk satır: {veri.toplam_atlanan()}",
    ]
    for dosya, sayi in veri.atlanan.items():
        satirlar.append(f"  {dosya}: {sayi}")
    if veri.hatalar:
        satirlar.append("Ayrıntı:")
        satirlar.extend(f"  - {hata}" for hata in veri.hatalar)
    return "\n".join(satirlar)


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
        "atlanan_satirlar": [
            {"dosya": h.dosya, "satir_no": h.satir_no, "neden": h.neden} for h in veri.hatalar
        ],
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


def json_yolu_hazirla(
    metin: str, klasor: Path = RAPOR_KLASORU, varsayilan: str = "rapor.json"
) -> Path:
    """Kullanıcının verdiği dosya adını kontrol edip .json uzantılı tam yolu döndürür.

    Boşsa varsayılan ad kullanılır; uzantı yoksa '.json' eklenir. Göreli adlar
    `klasor` (varsayılan: proje içindeki raporlar/) altına yerleşir; tam yol
    verilirse o yol kullanılır ama klasörü var olmalıdır. Başka uzantı verilmişse
    veya hedef bir klasörse ValueError fırlatır.
    """
    yol = Path(metin.strip() or varsayilan)
    if yol.suffix == "":
        yol = yol.with_name(yol.name + ".json")
    elif yol.suffix.lower() != ".json":
        raise ValueError(f"Dosya uzantısı .json olmalı (verilen: '{yol.suffix}').")
    if yol.is_absolute():
        if not yol.parent.is_dir():
            raise ValueError(f"Klasör bulunamadı: {yol.parent}")
    else:
        yol = klasor / yol
    if yol.is_dir():
        raise ValueError(f"'{yol}' bir klasör, dosya adı verin.")
    return yol.resolve()


def json_yaz(rapor: dict[str, Any], yol: Path) -> None:
    """Rapor sözlüğünü UTF-8 JSON dosyasına yazar; klasörü yoksa oluşturur."""
    yol.parent.mkdir(parents=True, exist_ok=True)
    with yol.open("w", encoding="utf-8") as dosya:
        json.dump(rapor, dosya, ensure_ascii=False, indent=2)
