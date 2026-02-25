from core.db import SQLiteWorker


def run_crawler_demo(
    db_name: str = "output/crawler.db",
    table_name: str = "documents",
    queries: tuple[str, ...] = ("договор", "контракт", "report", "оплата", "услуг"),
) -> None:
    """Показывает демо полнотекстового поиска и печатает результаты в консоль."""
    db_worker = SQLiteWorker(db_name=db_name)
    try:
        print("=" * 80)
        print("FTS DEMO SEARCH")
        print(f"db={db_name} | table={table_name}")
        print("=" * 80)

        for query in queries:
            results = db_worker.search_full_text(table_name=table_name, query=query, limit=3)
            print("\n" + "-" * 80)
            print(f"Query: {query}")
            print(f"Matches: {len(results)}")
            print("-" * 80)
            if not results:
                print("no matches")
                continue

            for index, item in enumerate(results, start=1):
                print(f"[{index}] id={item['id']} | score={item['score']:.4f}")
                print(
                    f"    name={item['name']} | title={item['title']}"
                )
                print(f"    path={item['path']}")
                print(f'    snippet: "{item["snippet"]}"')
                print("    " + "-" * 40)
                print()

        print("\n" + "=" * 80)
        print("FTS DEMO FINISHED")
        print("=" * 80)
    finally:
        db_worker.close()