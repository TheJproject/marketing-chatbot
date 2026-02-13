# ABOUTME: Contract tests for the database/data layer.
# ABOUTME: Validates CSV loading, query execution, and business query correctness.

import pytest

from src.database import execute_query, get_schema_summary


class TestCsvLoading:
    def test_row_count(self, test_db):
        """12,012 rows loaded from CSV.

        Implementation: Counts rows in the marketing_data table.
        Passing implies: All CSV rows were bulk-inserted without loss.
        """
        (count,) = test_db.execute("SELECT COUNT(*) FROM marketing_data").fetchone()
        assert count == 12_012

    def test_column_names(self, test_db):
        """All 14 snake_case columns are present in the table.

        Implementation: Queries PRAGMA table_info for column names.
        Passing implies: CSV headers were correctly mapped to snake_case.
        """
        cursor = test_db.execute("PRAGMA table_info(marketing_data)")
        columns = {row[1] for row in cursor.fetchall()}
        expected = {
            "year",
            "quarter",
            "month",
            "week",
            "date",
            "country",
            "media_category",
            "media_name",
            "communication",
            "campaign_category",
            "product",
            "campaign_name",
            "revenue",
            "cost",
        }
        assert columns == expected

    def test_date_range(self, test_db):
        """Data spans from 2020-08-24 to 2023-08-21.

        Implementation: Queries MIN and MAX of the date column.
        Passing implies: Full date range was loaded without truncation.
        """
        row = test_db.execute("SELECT MIN(date), MAX(date) FROM marketing_data").fetchone()
        assert row[0] == "2020-08-24"
        assert row[1] == "2023-08-21"


class TestQueryExecution:
    def test_select_returns_results(self, test_db):
        """Basic SELECT returns column names and rows.

        Implementation: Runs a simple SELECT with LIMIT.
        Passing implies: execute_query returns the expected (columns, rows) structure.
        """
        columns, rows = execute_query(test_db, "SELECT year, revenue FROM marketing_data LIMIT 5")
        assert columns == ["year", "revenue"]
        assert len(rows) == 5

    def test_write_rejected(self, test_db):
        """INSERT, DROP, and DELETE statements raise ValueError.

        Implementation: Attempts write operations and checks for ValueError.
        Passing implies: The read-only guard prevents data modification.
        """
        for sql in ["INSERT INTO marketing_data VALUES (1)", "DROP TABLE marketing_data", "DELETE FROM marketing_data"]:
            with pytest.raises(ValueError, match="Write operations are not allowed"):
                execute_query(test_db, sql)

    def test_invalid_sql_raises(self, test_db):
        """Malformed SQL raises an exception.

        Implementation: Runs a syntactically invalid query.
        Passing implies: SQLite errors propagate to the caller.
        """
        with pytest.raises(Exception):
            execute_query(test_db, "SELECT FROM WHERE")

    def test_auto_limit_applied(self, test_db):
        """Queries without LIMIT get LIMIT 500 appended.

        Implementation: Runs a SELECT * without LIMIT and checks row count.
        Passing implies: The safety cap prevents unbounded result sets.
        """
        _, rows = execute_query(test_db, "SELECT * FROM marketing_data")
        assert len(rows) == 500


class TestBusinessQueries:
    def test_no_2024_data(self, test_db):
        """Filtering by year=2024 returns zero rows.

        Implementation: Queries for year 2024.
        Passing implies: The dataset correctly has no 2024 data (trick question guard).
        """
        _, rows = execute_query(test_db, "SELECT * FROM marketing_data WHERE year = 2024")
        assert len(rows) == 0

    def test_profit_calculation(self, test_db):
        """SUM(revenue) - SUM(cost) computes a valid profit figure.

        Implementation: Computes total profit across all rows.
        Passing implies: Revenue and cost columns support arithmetic aggregation.
        """
        _, rows = execute_query(test_db, "SELECT ROUND(SUM(revenue) - SUM(cost), 2) AS profit FROM marketing_data")
        profit = rows[0][0]
        assert isinstance(profit, float)
        assert profit != 0

    def test_quarter_format(self, test_db):
        """WHERE quarter='2023 Q2' returns data.

        Implementation: Filters by a known quarter value.
        Passing implies: Quarter values use the "YYYY QN" format.
        """
        _, rows = execute_query(test_db, "SELECT * FROM marketing_data WHERE quarter = '2023 Q2' LIMIT 5")
        assert len(rows) > 0

    def test_top_n_ordering(self, test_db):
        """ORDER BY + LIMIT returns correct count in descending order.

        Implementation: Gets top 5 campaigns by revenue.
        Passing implies: Top-N query pattern works correctly.
        """
        _, rows = execute_query(
            test_db,
            "SELECT campaign_name, SUM(revenue) as total_rev FROM marketing_data "
            "GROUP BY campaign_name ORDER BY total_rev DESC LIMIT 5",
        )
        assert len(rows) == 5
        revenues = [row[1] for row in rows]
        assert revenues == sorted(revenues, reverse=True)


class TestSchemaSummary:
    def test_schema_summary_contains_columns(self, test_db):
        """Schema summary includes all column names.

        Implementation: Checks get_schema_summary output for column presence.
        Passing implies: The system prompt will contain full schema context.
        """
        summary = get_schema_summary(test_db)
        assert "revenue" in summary
        assert "media_category" in summary
        assert "campaign_name" in summary

    def test_schema_summary_contains_row_count(self, test_db):
        """Schema summary includes the total row count.

        Implementation: Checks for "12012" in the summary.
        Passing implies: The LLM knows the dataset size.
        """
        summary = get_schema_summary(test_db)
        assert "12012" in summary
