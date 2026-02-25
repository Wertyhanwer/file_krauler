from core.scanner.scanner import Scaner
from core.db import SQLiteWorker

from crawler_demo_search import run_crawler_demo


def main(path: str, db_name: str = "output/crawler.db", table_name: str = "documents") -> None:
    """Запускает полный конвейер: сканирование, импорт CSV в SQLite и сборка FTS."""
    csv_path = "output/records.csv"
    scanner = Scaner(path, csv_path=csv_path)
    scanner.scan()
    print(f"Scan errors: {len(scanner.errors)}")

    db_worker = SQLiteWorker(db_name=db_name)
    try:
        imported_rows = db_worker.import_table_from_csv(csv_path=csv_path, table_name=table_name)
        print(f"Imported rows: {imported_rows}")
        db_worker.build_fts_index(table_name=table_name)
    finally:
        db_worker.close()

    run_crawler_demo()




if __name__ == '__main__':
    main("files")

