#!/usr/bin/env python3
"""Best Buy Canada price-protection tracker for the Samsung M70H 65" (SKU 19779750).

Checks the current price, logs it to a CSV, and alerts if it falls below what
you paid. Stops checking after the 30-day price-protection window ends.

- On GitHub Actions: opens a GitHub issue (GitHub emails you), only when the
  price is lower than any drop already reported.
- On a Mac: shows a macOS notification.
"""
import csv
import json
import os
import re
import subprocess
import sys
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path

SKU = "19779750"
PAID = 699.99                        # price paid before tax
PURCHASE_DATE = date(2026, 12, 19)
PROTECTION_ENDS = date(2027, 1, 18)  # 30 days after purchase
PRODUCT_URL = f"https://www.bestbuy.ca/en-ca/product/{SKU}"
API_URL = f"https://www.bestbuy.ca/api/v2/json/product/{SKU}?lang=en-CA"
GITHUB_USER = "emergingTechExplorer"
LABEL = "price-drop"

HERE = Path(__file__).resolve().parent
LOG = Path(os.environ.get("PRICE_LOG", HERE / "price_log.csv"))
ON_GITHUB = os.environ.get("GITHUB_ACTIONS") == "true"


def fetch_price() -> dict:
    req = urllib.request.Request(API_URL, headers={
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36",
        "Accept": "application/json",
    })
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.load(resp)
    return {
        "sale": data.get("salePrice"),
        "regular": data.get("regularPrice"),
        "sale_ends": data.get("SaleEndDate") or "",
    }


def log_row(*row) -> None:
    LOG.parent.mkdir(parents=True, exist_ok=True)
    new_file = not LOG.exists()
    with LOG.open("a", newline="") as f:
        w = csv.writer(f)
        if new_file:
            w.writerow(["checked_at", "current_price", "regular_price", "sale_ends", "note"])
        w.writerow([datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), *row])  # UTC


def gh(*args: str) -> str:
    return subprocess.run(["gh", *args], capture_output=True, text=True, check=True).stdout


def alert_github(price: float, diff: float, days_left: int) -> None:
    # Only alert when this price is lower than every drop already reported.
    issues = json.loads(gh("issue", "list", "--label", LABEL, "--state", "all",
                           "--json", "title", "--limit", "200"))
    reported = [float(m.group(1)) for i in issues
                if (m := re.search(r"\$([\d.]+)", i["title"]))]
    if reported and price >= min(reported):
        print(f"Already reported a drop to ${min(reported):.2f}; no new issue.")
        return
    subprocess.run(["gh", "label", "create", LABEL, "--color", "d73a4a", "--force"],
                   capture_output=True, check=False)
    title = f"Price drop: ${price:.2f} (paid ${PAID:.2f}) - claim ${diff:.2f} back"
    body = (
        f"@{GITHUB_USER} the Samsung M70H 65\" dropped to **${price:.2f}** at Best Buy.\n\n"
        f"- You paid: ${PAID:.2f} (before tax) on {PURCHASE_DATE}\n"
        f"- Difference: **${diff:.2f}** (plus tax)\n"
        f"- Price protection ends: {PROTECTION_ENDS} ({days_left} days left)\n\n"
        f"Product: {PRODUCT_URL}\n\n"
        "Contact Best Buy with your receipt to claim the difference."
    )
    gh("issue", "create", "--title", title, "--body", body, "--label", LABEL)
    print(f"Opened issue: {title}")


def alert_mac(price: float, diff: float, days_left: int) -> None:
    message = (f"Now ${price:.2f} (you paid ${PAID:.2f}). Claim ${diff:.2f} back - "
               f"{days_left} days left. {PRODUCT_URL}")
    script = (f'display notification {json.dumps(message)} '
              f'with title {json.dumps("📺 TV price dropped!")} sound name "Glass"')
    subprocess.run(["osascript", "-e", script], check=False)


def main() -> int:
    today = date.today()
    if today > PROTECTION_ENDS:
        print(f"Price protection ended {PROTECTION_ENDS}; nothing to do.")
        return 0

    try:
        p = fetch_price()
    except Exception as e:  # network / blocked / format change
        print(f"Fetch failed: {e}", file=sys.stderr)
        log_row("", "", "", f"ERROR: {e}")
        return 1

    price = p["sale"] if p["sale"] is not None else p["regular"]
    dropped = price is not None and price < PAID
    log_row(price, p["regular"], p["sale_ends"],
            f"DROP: ${PAID - price:.2f} below paid" if dropped else "")
    print(f"{datetime.now():%Y-%m-%d %H:%M}  current ${price}  (paid ${PAID}, regular ${p['regular']})")

    if dropped:
        diff, days_left = PAID - price, (PROTECTION_ENDS - today).days
        (alert_github if ON_GITHUB else alert_mac)(price, diff, days_left)
    return 0


if __name__ == "__main__":
    sys.exit(main())
