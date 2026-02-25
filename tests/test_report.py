import sys
from pathlib import Path

import pytest
import report as report_module


@pytest.fixture
def sample_rows():
    """Пример строк csv как список dict."""
    return [
        {"country": "United States", "year": "2023", "gdp": "25462", "gdp_growth": "2.1"},
        {"country": "United States", "year": "2022", "gdp": "23315", "gdp_growth": "2.1"},
        {"country": "China", "year": "2023", "gdp": "17963", "gdp_growth": "5.2"},
        {"country": "China", "year": "2022", "gdp": "17734", "gdp_growth": "3.0"},
        {"country": "Germany", "year": "2023", "gdp": "4086", "gdp_growth": "-0.3"},
    ]


@pytest.fixture
def csv_file(tmp_path):
    """Временный csv файл с экономическими данными."""

    def _write(content):
        path = tmp_path / "data.csv"
        path.write_text(content, encoding="utf-8")
        return path

    return _write


class TestAverageGdpReport:
    """Тесты отчёта average-gdp."""

    def test_returns_headers_and_data(self, sample_rows):
        headers, data = report_module.average_gdp_report(sample_rows)
        assert headers == ("country", "gdp")
        assert isinstance(data, list)
        assert len(data) == 3

    def test_average_gdp_calculation(self, sample_rows):
        _, data = report_module.average_gdp_report(sample_rows)
        by_country = dict(data)
        assert by_country["United States"] == pytest.approx(24388.5)
        assert by_country["China"] == pytest.approx(17848.5)
        assert by_country["Germany"] == pytest.approx(4086.0)

    def test_sorted_by_gdp_descending(self, sample_rows):
        _, data = report_module.average_gdp_report(sample_rows)
        gdp_values = [row[1] for row in data]
        assert gdp_values == sorted(gdp_values, reverse=True)

    def test_skips_invalid_gdp(self):
        rows = [
            {"country": "A", "gdp": "100"},
            {"country": "A", "gdp": "not_a_number"},
            {"country": "A", "gdp": "200"},
        ]
        _, data = report_module.average_gdp_report(rows)
        assert len(data) == 1
        assert data[0][0] == "A"
        assert data[0][1] == pytest.approx(150.0)

    def test_empty_rows(self):
        _, data = report_module.average_gdp_report([])
        assert data == []


class TestLoadData:
    """Тесты загрузки данных из csv."""

    def test_reads_single_file(self, csv_file):
        content = "country,year,gdp\nUSA,2023,100\nChina,2023,200\n"
        path = csv_file(content)
        rows = report_module.load_data([path])
        assert len(rows) == 2
        assert rows[0]["country"] == "USA"
        assert rows[0]["gdp"] == "100"
        assert rows[1]["country"] == "China"
        assert rows[1]["gdp"] == "200"

    def test_reads_multiple_files(self, csv_file, tmp_path):
        path1 = tmp_path / "a.csv"
        path1.write_text("country,gdp\nA,10\n", encoding="utf-8")
        path2 = tmp_path / "b.csv"
        path2.write_text("country,gdp\nB,20\n", encoding="utf-8")
        rows = report_module.load_data([path1, path2])
        assert len(rows) == 2
        assert rows[0]["country"] == "A"
        assert rows[1]["country"] == "B"

    def test_missing_file_raises(self, tmp_path):
        missing = tmp_path / "nonexistent.csv"
        assert not missing.exists()
        with pytest.raises(FileNotFoundError) as exc_info:
            report_module.load_data([missing])
        assert "не найден" in str(exc_info.value) or "not found" in str(exc_info.value).lower() or str(missing) in str(exc_info.value)


class TestReportRegistry:
    """Тесты реестра отчётов."""

    def test_average_gdp_registered(self):
        assert "average-gdp" in report_module.REPORTS
        assert callable(report_module.REPORTS["average-gdp"])


class TestMainIntegration:
    """Интеграционные тесты CLI."""

    def test_cli_via_subprocess(self, csv_file):
        content = "country,year,gdp\nUSA,2023,100\nUSA,2022,200\n"
        path = csv_file(content)
        import subprocess

        project_root = Path(report_module.__file__).resolve().parent
        result = subprocess.run(
            [sys.executable, "-m", "report", "--files", str(path), "--report", "average-gdp"],
            capture_output=True,
            text=True,
            cwd=str(project_root),
        )
        assert result.returncode == 0, result.stderr
        assert "USA" in result.stdout
        assert "gdp" in result.stdout or "150" in result.stdout
