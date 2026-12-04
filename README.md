# Kütüphane Yönetim Aracı

Üye, kitap ve ödünç kayıtlarını CSV'den okuyan; gecikmeleri ve ceza tutarını (TL, `Decimal`)
hesaplayan; menüden veya komut satırından kullanılabilen ve metin + JSON rapor üreten bir
Python konsol uygulaması.

## Kurulum

```bash
python -m pip install -r requirements.txt   # sadece pytest gerekir
```

Python 3.10+ gerekir (`str | None` tip sözdizimi için).

## Kullanım

```bash
python -m kutuphane --gecikenler            # gecikmiş ödünçler tablosu
python -m kutuphane --ceza U01              # bir üyenin ceza dökümü
python -m kutuphane --uyeler                # tüm üyeler (ödünç sayısı, ceza)
python -m kutuphane --kitaplar              # tüm kitaplar ve kimde oldukları
python -m kutuphane --oduncler              # tüm ödünç kayıtları
python -m kutuphane --ozet                  # kayıt sayıları + atlanan satırlar ve nedenleri
python -m kutuphane --json rapor.json       # raporlar/rapor.json dosyasına yazar
python -m kutuphane --json rapor.json --uzerine-yaz   # var olan dosyanın üzerine yaz
python -m kutuphane --en-cok-geciken        # serbest ek özellik
python -m kutuphane                         # menülü mod
python -m pytest -q                         # testler
```

Ortak seçenekler:

- `--bugun 2026-12-04`: hesaplamayı belirli bir güne göre yapar (varsayılan: bugün).
- `--veri KLASOR`: CSV klasörü (varsayılan: `data/`).

JSON raporları proje içindeki `raporlar/` klasörüne kaydedilir (klasör yoksa oluşturulur).
Uzantı verilmezse `.json` eklenir; başka bir yere kaydetmek için tam yol verin
(ör. `--json C:\Users\...\rapor.json`). Klasör git'e eklenmez.

## Kural

```
gecikme gunu = max(0, (bugun - alis gunu) - 14)
ceza         = gecikme gunu * 2.50 TL   (Decimal, 2 ondalık, ROUND_HALF_UP)
```

## Proje yapısı (katmanlar)

```
kutuphane/
  __main__.py   python -m kutuphane giriş noktası
  model.py      Uye, Kitap, Odunc sınıfları (+ gecikme/ceza metotları)
  cekirdek.py   saf fonksiyonlar: gecikme_gunu, ceza_hesapla, toplam_ceza
  veri.py       CSV okuma, başlık kontrolü, bozuk satır temizleme
  rapor.py      gecikenler / üye cezası / en çok geciken + metin ve JSON rapor
  menu.py       seç → işlem → tekrar döngüsü
  cli.py        argparse komutları, hata yakalama, çıkış kodları
data/           örnek CSV'ler (bilerek bozuk satırlar içerir)
tests/          pytest testleri
```

Bağımlılık yönü tek taraflıdır: `cli/menu → rapor → veri → model → cekirdek`.
`cekirdek` hiçbir şeye bağlı değildir; dosya okumaz, ekrana basmaz.

## Sekiz haftanın karşılığı

| Hafta | Konu | Projede nerede |
|---|---|---|
| 1–2 | koşul, döngü, girdi | `menu.py` — `while True` menü döngüsü, `input` ile seçim |
| 3 | sınıflar | `model.py` — `Uye`, `Kitap`, `Odunc` (`gecikme`, `ceza`, `gecikmis_mi`) |
| 4 | modüller | `kutuphane/` paketi, 6 katmana bölünmüş |
| 5 | dosya / istisna / CLI | `veri.py` CSV okuma + `VeriHatasi`; `cli.py` argparse |
| 6 | kalite | tüm imzalarda tip ipucu, docstring; `tests/` altında 24 pytest testi |
| 7 | proje / Git | anlamlı commit geçmişi, `.gitignore` |
| 8 | veri katmanı | bozuk satır atlama + sayma, `Decimal` ceza, `json_yaz` |

## Hata davranışı

- Dosya yoksa ya da başlık yanlışsa program çökmez: `Hata: ...` yazar ve çıkış kodu 1 döner.
- Bozuk satırlar (boş alan, hatalı/gelecek tarih, bilinmeyen üye/kitap) atlanır ve
  `Uyarı: odunc.csv dosyasında 6 bozuk satır atlandı.` şeklinde bildirilir.
- Bilinmeyen üye (`--ceza U99`) anlamlı mesaj ve çıkış kodu 1 verir.

## Serbest ek özellik

**En çok geciken üye** (`--en-cok-geciken` / menüde 4): tüm ödünçlerindeki toplam gecikme
günü en yüksek olan üyeyi gösterir; JSON raporda da `en_cok_geciken_uye` alanı olarak yer alır.

## Tasarım günlüğü / savunma

<!-- Bu bölümü teslimden önce KENDİ cümlelerinle yeniden yaz. -->

- **Para neden `Decimal`?** `0.1 + 0.2` float'ta `0.30000000000000004` olur; para hesabında
  kuruş hatası kabul edilemez. Ceza `Decimal("2.50")` ile çarpılıp `quantize` ile 2 ondalığa
  yuvarlanır. JSON'a da float değil metin (`"47.50"`) olarak yazılır ki hassasiyet kaybolmasın.
- **Neden saf fonksiyonlar?** `gecikme_gunu` ve `ceza_hesapla` sadece girdi alıp değer
  döndürür; bu yüzden dosya ya da ekran olmadan test edilebilir.
- **`--bugun` neden var?** "Bugün" her gün değiştiği için testler ve örnek çıktılar sabit bir
  tarihle tekrarlanabilir olsun diye.
- **Gelecek tarihli ödünç** çekirdekte `ValueError` verir; veri katmanı bu satırları bozuk
  sayıp atlar, böylece program çökmez.
- **Menü testi:** `menuyu_calistir` `input`/`print` yerine `girdi`/`yaz` parametreleri alır;
  testte sahte girdi verilerek döngü denenir.

## Yapay zekâ kullanımı

<!-- Bu bölümü KENDİ deneyiminle doldur: hoca burada senin cümlelerini arıyor. -->

- **Nerede yardım aldım:** Proje iskeleti, CSV okuma/temizleme kodu, testler ve README taslağı
  için Claude (yapay zekâ) kullandım. Ürettiği her satırı okuyup çalıştırarak doğruladım.
- **Değiştirdiğim / reddettiğim karar:** İlk taslakta "en çok geciken üye" metni hem `cli.py`
  hem `menu.py` içinde ayrı ayrı yazılmıştı; tekrar olduğu için `rapor.en_cok_geciken_metni`
  fonksiyonuna taşıdım. Ayrıca CSV'de fazla sütun kontrolü için `# type: ignore` gerektiren bir
  kod vardı; okunması ve savunması zor olduğu için kaldırdım (eksik/boş alan kontrolü yeterli).
