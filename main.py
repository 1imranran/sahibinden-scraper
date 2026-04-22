import argparse
import asyncio
from typing import Optional

from utils.database import DatabaseHandler
from utils.scraper import scrape_sahibinden


def positive_int(value: str) -> int:
    parsed_value = int(value)
    if parsed_value < 1:
        raise argparse.ArgumentTypeError("değeri 1 veya daha büyük bir tam sayı olmalıdır")
    return parsed_value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Sahibinden araç ilanı scraper")
    parser.add_argument("--search", required=True, help="Aranacak araç veya model")
    parser.add_argument("--year-min", dest="year_min", help="Minimum yıl filtresi")
    parser.add_argument("--year-max", dest="year_max", help="Maksimum yıl filtresi")
    parser.add_argument("--engine", dest="engine", help="Motor hacmi filtresi")
    parser.add_argument("--transmission", dest="transmission", help="Vites filtresi")
    parser.add_argument(
        "--concurrency",
        type=positive_int,
        default=10,
        help="Paralel tab sayısı (1 veya daha büyük)",
    )
    parser.add_argument(
        "--max-pages",
        type=positive_int,
        help="En fazla işlenecek sonuç sayfası (1 veya daha büyük)",
    )
    parser.add_argument("--headless", action="store_true", help="Tarayıcıyı görünmez çalıştır")
    parser.add_argument("--export-csv", dest="export_csv", help="Ham ilan verisini CSV dışa aktar")
    parser.add_argument(
        "--export-avg-csv",
        dest="export_avg_csv",
        help="Marka/model ortalama fiyat analizini CSV dışa aktar",
    )
    parser.add_argument(
        "--print-analysis",
        action="store_true",
        help="Marka/model ortalama fiyat analizini terminale yazdır",
    )
    return parser


def print_average_prices(rows):
    if not rows:
        print("Analiz için kayıt bulunamadı.")
        return

    print("\nMarka / Model Ortalama Fiyat Analizi")
    print("-" * 80)
    print(f"{'Marka':<20} {'Model':<25} {'İlan':>8} {'Ortalama Fiyat':>20}")
    print("-" * 80)
    for row in rows:
        print(
            f"{row['marka'][:20]:<20} "
            f"{row['model'][:25]:<25} "
            f"{row['ilan_sayisi']:>8} "
            f"{row['ortalama_fiyat']:>20}"
        )


async def async_main(args: argparse.Namespace):
    summary = await scrape_sahibinden(
        arama=args.search,
        yil_min=args.year_min,
        yil_max=args.year_max,
        motor_hacmi=args.engine,
        vites=args.transmission,
        concurrency=args.concurrency,
        max_pages=args.max_pages,
        headless=args.headless,
    )

    print(
        "Scrape tamamlandı: "
        f"{summary['pages_discovered']} sayfa bulundu, "
        f"{summary['pages_scraped']} sayfa işlendi, "
        f"{summary['records_found']} ilan bulundu, "
        f"{summary['records_inserted']} yeni kayıt eklendi."
    )

    if not any([args.export_csv, args.export_avg_csv, args.print_analysis]):
        return

    db = DatabaseHandler()
    try:
        if args.export_csv:
            count = db.export_records_csv(args.export_csv)
            print(f"Ham CSV oluşturuldu: {args.export_csv} ({count} kayıt)")

        averages = None
        if args.export_avg_csv or args.print_analysis:
            averages = db.average_prices()

        if args.export_avg_csv and averages is not None:
            count = db.export_average_prices_csv(args.export_avg_csv)
            print(f"Analiz CSV oluşturuldu: {args.export_avg_csv} ({count} satır)")

        if args.print_analysis and averages is not None:
            print_average_prices(averages)
    finally:
        db.close()


if __name__ == "__main__":
    parser = build_parser()
    asyncio.run(async_main(parser.parse_args()))
