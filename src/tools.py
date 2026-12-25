"""Read-only tools the agent can use."""
import math
from pathlib import Path
import json
import duckdb

DATA = "data/sample.parquet"


def top_campaigns():
    """The three campaigns with the most clicks."""
    rows = duckdb.sql(f"""
        SELECT campaign FROM '{DATA}' WHERE click = 1
        GROUP BY campaign ORDER BY count(*) DESC, campaign LIMIT 3
    """).fetchall()
    return {"campaigns": [r[0] for r in rows]}


def compare_rates(sales_before, clicks_before, sales_after, clicks_after):
    """Two-proportion z-test: is the change bigger than normal random variation?"""
    if not clicks_before or not clicks_after:
        return {"verdict": "not enough data"}
    before = sales_before / clicks_before
    after = sales_after / clicks_after
    pooled = (sales_before + sales_after) / (clicks_before + clicks_after)
    error = math.sqrt(pooled * (1 - pooled) * (1 / clicks_before + 1 / clicks_after))
    if error == 0:
        return {"verdict": "no clear change"}
    p_value = math.erfc(abs(after - before) / error / math.sqrt(2))
    if p_value >= 0.05:
        verdict = "no clear change"
    else:
        verdict = "got better" if after > before else "got worse"
    return {"p_value": round(p_value, 2), "verdict": verdict}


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
        """, [campaign, first, last]).fetchall()[0]
        rate = round(100 * sales / clicks, 2) if clicks else None
        result[name] = {"clicks": clicks, "sales": sales, "sales_per_100_clicks": rate}
    before, after = result["previous_week"], result["latest_week"]
    result["comparison"] = compare_rates(before["sales"], before["clicks"],
                                         after["sales"], after["clicks"])
    return result

LOG = Path("changes.json")


def find_changes():
    """Which of the 30 biggest campaigns changed more than chance would explain?"""
    rows = duckdb.sql(f"""
        SELECT campaign FROM '{DATA}' WHERE click = 1
        GROUP BY campaign ORDER BY count(*) DESC, campaign LIMIT 30
    """).fetchall()
    results = [get_metrics(r[0]) for r in rows]
    return {"changed": [r for r in results
                        if r["comparison"]["verdict"] in ("got better", "got worse")]}


def applied_changes():
    return json.loads(LOG.read_text()) if LOG.exists() else []


def propose_change(campaign: int, percent: int, reason: str):
    """Check the budget rules. This function never changes anything."""
    verdict = get_metrics(campaign)["comparison"]["verdict"]
    if percent == 0 or abs(percent) > 20:
        return {"status": "refused", "why": "A change must be between 1% and 20%."}
    needed = "got better" if percent > 0 else "got worse"
    if verdict != needed:
        return {"status": "refused", "why": f"The data says: {verdict}."}
    if any(c["campaign"] == campaign for c in applied_changes()):
        return {"status": "refused", "why": "This campaign was already changed."}
    return {"status": "needs approval", "campaign": campaign,
            "percent": percent, "reason": reason}


def approve(proposal):
    """Only a person can approve. The model cannot call this function."""
    print("\nPROPOSAL:", proposal)
    if input("Type yes to approve: ").strip().lower() != "yes":
        return {"status": "rejected by the user"}
    LOG.write_text(json.dumps(applied_changes() + [proposal], indent=2))
    return {"status": "applied (simulated)"}