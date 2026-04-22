import csv
import os
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional

import psycopg2
from dotenv import load_dotenv

load_dotenv()

LISTING_COLUMNS = [
    "baslik",
    "marka",
    "model",
    "motor",
    "renk",
    "yil",
    "kilometre",
    "fiyat",
    "tarih",
    "adres",
    "resim_url",
]

AVERAGE_COLUMNS = ["marka", "model", "ilan_sayisi", "ortalama_fiyat"]


class DatabaseHandler:
    def __init__(self, db_type: Optional[str] = None):
        self.db_type = (db_type or os.getenv("DB_TYPE") or "sqlite").strip().lower()
        self.conn = None
        self.cursor = None

        if self.db_type == "sqlite":
            db_path = os.getenv("SQLITE_DB_PATH")
            if not db_path:
                raise ValueError("SQLITE_DB_PATH environment variable is not set")
            self.conn = sqlite3.connect(db_path, check_same_thread=False)
            self.conn.row_factory = sqlite3.Row
        elif self.db_type == "postgres":
            self.conn = psycopg2.connect(
                host=os.getenv("POSTGRES_HOST"),
                dbname=os.getenv("POSTGRES_DB"),
                user=os.getenv("POSTGRES_USER"),
                password=os.getenv("POSTGRES_PASSWORD"),
                port=int(os.getenv("POSTGRES_PORT", "5432")),
            )
        else:
            raise ValueError(f"Desteklenmeyen veri tabanı tipi: {self.db_type}")

        self.cursor = self.conn.cursor()
        self._create_table()

    def _create_table(self):
        id_column = "SERIAL PRIMARY KEY" if self.db_type == "postgres" else "INTEGER PRIMARY KEY"
        self.cursor.execute(
            f"""
            CREATE TABLE IF NOT EXISTS sahibinden(
                id {id_column},
                baslik VARCHAR(150),
                marka VARCHAR(30),
                model VARCHAR(100),
                motor VARCHAR(75),
                renk VARCHAR(20),
                yil INT,
                kilometre INT,
                fiyat INT,
                tarih VARCHAR(100),
                adres VARCHAR(100),
                resim_url VARCHAR(300)
            )
            """
        )
        self.conn.commit()

    def _placeholder(self) -> str:
        return "%s" if self.db_type == "postgres" else "?"

    def _row_to_dict(self, row: Any, columns: List[str]) -> Dict[str, Any]:
        if isinstance(row, sqlite3.Row):
            return {column: row[column] for column in columns}
        return dict(zip(columns, row))

    def add_data(self, data: Dict[str, Any]) -> bool:
        placeholder = self._placeholder()
        exists_query = f"""
            SELECT 1 FROM sahibinden
            WHERE baslik={placeholder} AND motor={placeholder} AND adres={placeholder}
        """
        self.cursor.execute(exists_query, (data["baslik"], data["motor"], data["adres"]))

        if self.cursor.fetchone():
            return False

        value_placeholders = ", ".join([placeholder] * len(LISTING_COLUMNS))
        insert_query = f"""
            INSERT INTO sahibinden ({", ".join(LISTING_COLUMNS)})
            VALUES ({value_placeholders})
        """
        self.cursor.execute(insert_query, tuple(data[column] for column in LISTING_COLUMNS))
        self.conn.commit()
        return True

    def insert_many(self, records: List[Dict[str, Any]]) -> int:
        inserted_count = 0
        for record in records:
            try:
                if self.add_data(record):
                    inserted_count += 1
            except Exception:
                self.conn.rollback()
                raise
        return inserted_count

    def fetch_all(self) -> List[Dict[str, Any]]:
        self.cursor.execute(
            f"SELECT {', '.join(LISTING_COLUMNS)} FROM sahibinden ORDER BY id ASC"
        )
        rows = self.cursor.fetchall()
        return [self._row_to_dict(row, LISTING_COLUMNS) for row in rows]

    def average_prices(self) -> List[Dict[str, Any]]:
        self.cursor.execute(
            """
            SELECT marka, model, COUNT(*) AS ilan_sayisi, AVG(fiyat) AS ortalama_fiyat
            FROM sahibinden
            WHERE fiyat > 0
            GROUP BY marka, model
            ORDER BY marka ASC, model ASC
            """
        )
        rows = self.cursor.fetchall()
        result: List[Dict[str, Any]] = []
        for row in rows:
            item = self._row_to_dict(row, AVERAGE_COLUMNS)
            item["ilan_sayisi"] = int(item["ilan_sayisi"] or 0)
            item["ortalama_fiyat"] = int(round(float(item["ortalama_fiyat"] or 0)))
            result.append(item)
        return result

    def export_records_csv(self, output_path: str) -> int:
        records = self.fetch_all()
        self._write_csv(output_path, LISTING_COLUMNS, records)
        return len(records)

    def export_average_prices_csv(self, output_path: str) -> int:
        averages = self.average_prices()
        self._write_csv(output_path, AVERAGE_COLUMNS, averages)
        return len(averages)

    def _write_csv(self, output_path: str, columns: List[str], rows: List[Dict[str, Any]]):
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", newline="", encoding="utf-8-sig") as csv_file:
            writer = csv.DictWriter(csv_file, fieldnames=columns)
            writer.writeheader()
            writer.writerows(rows)

    def close(self):
        if self.cursor:
            self.cursor.close()
            self.cursor = None
        if self.conn:
            self.conn.close()
            self.conn = None

    def __del__(self):
        self.close()


def veri_ekle(marka, motor, renk, ilan_model, yil, ilan_basligi, ilan_kilometre, ilan_fiyati, ilan_tarihi, ilan_sehir, resim_url):
    db = DatabaseHandler()
    try:
        db.add_data(
            {
                "baslik": ilan_basligi,
                "marka": marka,
                "model": ilan_model,
                "motor": motor,
                "renk": renk,
                "yil": yil,
                "kilometre": ilan_kilometre,
                "fiyat": ilan_fiyati,
                "tarih": ilan_tarihi,
                "adres": ilan_sehir,
                "resim_url": resim_url,
            }
        )
    finally:
        db.close()


if __name__ == "__main__":
    print("Fonksiyonlar başarıyla içeri aktarıldı.")
