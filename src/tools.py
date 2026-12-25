"""Read-only tools the agent can use."""
import duckdb

DATA = "data/sample.parquet"


def top_campaigns():
    """The three campaigns with the most clicks."""
    rows = duckdb.sql(f"""
        SELECT campaign FROM '{DATA}' WHERE click = 1
        GROUP BY campaign ORDER BY count(*) DESC, campaign LIMIT 3
    """).fetchall()
    return {"campaigns": [r[0] for r in rows]}


def get_metrics(campaign: int, today: int = 31):
    """Compare two weeks fairly: count only sales within 3 days of the click."""
    result = {"campaign": campaign}
    periods = {"previous_week": (today - 16, today - 10),
               "latest_week": (today - 9, today - 3)}
    for name, (first, last) in periods.items():
        clicks, sales = duckdb.execute(f"""
            SELECT count(*),
                   count(DISTINCT conversion_id) FILTER (
                       WHERE conversion = 1
                       AND conversion_timestamp - timestamp <= 3 * 86400)
            FROM '{DATA}'
            WHERE click = 1 AND campaign = ? AND day BETWEEN ? AND ?
        """, [campaign, first, last]).fetchone()
        rate = round(100 * sales / clicks, 2) if clicks else None
        result[name] = {"clicks": clicks, "sales": sales, "sales_per_100_clicks": rate}
    return result