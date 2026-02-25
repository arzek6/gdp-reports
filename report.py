import argparse
import csv
import statistics
import sys
from pathlib import Path

REPORTS = {}


def report(name):
    """Декоратор для регистрации отчёта в реестре."""

    def decorator(fn):
        REPORTS[name] = fn
        return fn

    return decorator


@report("average-gdp")
def average_gdp_report(rows):
    """
    Основная фунцкция для генерации отчетов
    """
    by_country = {}
    for row in rows:
        country = row.get("country", "").strip()
        try:
            gdp = float(row.get("gdp", 0))
            gdp = round(gdp, 2)
        except (ValueError, TypeError):
            continue
        if country not in by_country:
            by_country[country] = []
        by_country[country].append(gdp)

    result = []
    for country, gdp_values in by_country.items():
        if gdp_values:
            result.append((country, statistics.mean(gdp_values)))

    result.sort(key=lambda x: x[1], reverse=True)
    headers = ("country", "gdp")
    return headers, result


def load_data(file_paths):
    """
    Функция для чтения csv файла
    """
    all_rows = []
    for path in file_paths:
        path = Path(path)
        if not path.exists():
            raise FileNotFoundError(f"Файл не найден: {path}")
        with path.open(newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            if reader.fieldnames is None:
                continue
            for row in reader:
                all_rows.append(row)
    return all_rows


def main():
    parser = argparse.ArgumentParser(
        description="Формирование отчётов по макроэкономическим данным."
    )
    parser.add_argument(
        "--files",
        nargs="+",
        required=True,
        help="Пути к CSV с данными",
    )
    parser.add_argument(
        "--report",
        required=True,
        choices=list(REPORTS.keys()),
        help="Название отчёта для формирования",
    )
    args = parser.parse_args()

    try:
        rows = load_data(args.files)
    except FileNotFoundError as e:
        print(f"Ошибка: {e}", file=sys.stderr)
        sys.exit(1)

    if not rows:
        print("Нет данных для формирования отчёта.", file=sys.stderr)
        sys.exit(1)

    report_fn = REPORTS[args.report]
    headers, data = report_fn(rows)

    try:
        from tabulate import tabulate
    except ImportError:
        print("\t".join(headers))
        for row in data:
            print("\t".join(str(c) for c in row))
        return

    print(
        tabulate(
            data,
            headers=headers,
            tablefmt="grid",
            showindex=range(1, len(data) + 1),
            floatfmt=("", "", ".2f"),
        )
    )


if __name__ == "__main__":
    main()
