# Sahibinden.com Web Scraper

Bu proje, Sahibinden araç ilanlarını Python + Playwright ile toplayıp SQLite veya PostgreSQL veritabanına kaydeder. Scrape tamamlandıktan sonra ham ilan verisini CSV olarak dışa aktarabilir ve marka/model bazında ortalama fiyat analizi üretebilir.

## Özellikler

- Playwright tabanlı tarayıcı otomasyonu
- Kalıcı tarayıcı oturumu ile daha stabil scraping akışı
- 10 paralel tab desteği
- SQLite veya PostgreSQL kayıt desteği
- Ham ilan CSV export
- Marka/model bazlı ortalama fiyat analizi
- Yıl, motor hacmi ve vites filtresi

## Gereksinimler

- Python 3.10+
- Chromium tabanlı Playwright browser
- SQLite veya PostgreSQL

## Kurulum

```bash
git clone https://github.com/0Baris/sahibinden-scraper.git
cd sahibinden-scraper
pip install -r requirements.txt
playwright install chromium
```

`.env` dosyasını düzenleyin:

```env
DB_TYPE=sqlite
SQLITE_DB_PATH=sahibinden.db

POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=postgres
POSTGRES_USER=postgres
POSTGRES_PASSWORD=1234
```

## Kullanım

Temel scrape:

```bash
python main.py --search "Renault Clio"
```

Filtrelerle birlikte:

```bash
python main.py \
  --search "Renault Clio" \
  --year-min 2016 \
  --year-max 2018 \
  --engine 1.5 \
  --transmission Otomatik
```

10 paralel tab ile belirli sayfa limiti koyarak çalıştırma:

```bash
python main.py --search "Volkswagen Golf" --concurrency 10 --max-pages 5
```

Ham veriyi CSV dışa aktarma:

```bash
python main.py \
  --search "Renault Clio" \
  --export-csv exports/ilanlar.csv
```

Marka/model ortalama fiyat analizi:

```bash
python main.py \
  --search "Renault Clio" \
  --print-analysis \
  --export-avg-csv exports/ortalama-fiyatlar.csv
```

Tarayıcıyı görünmez çalıştırmak için:

```bash
python main.py --search "Renault Clio" --headless
```

## Çıktılar

Ham CSV şu alanları içerir:

- `baslik`
- `marka`
- `model`
- `motor`
- `renk`
- `yil`
- `kilometre`
- `fiyat`
- `tarih`
- `adres`
- `resim_url`

Analiz CSV şu alanları içerir:

- `marka`
- `model`
- `ilan_sayisi`
- `ortalama_fiyat`

## Notlar

- Kalıcı tarayıcı oturumu `.playwright-state/` altında tutulur.
- Site challenge veya hız kısıtı gösterirse scraper kontrollü şekilde bekleyip yeniden dener.
- `--concurrency` ve `--max-pages` parametreleri verildiğinde `1` veya daha büyük olmalıdır; aksi durumda CLI scrape başlamadan önce açıklayıcı bir hata ile durur.
- İlk doğrulama için `--max-pages 1` veya `--max-pages 2` ile smoke test yapmanız iyi olur.
