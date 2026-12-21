# Samsung TV price tracker

**Live page:** https://emergingtechexplorer.github.io/samsung-tv-price-tracker/

Watches the Best Buy Canada price of the Samsung M70H 65" (SKU 19779750) during the
30-day price-protection window (bought Dec 19, 2026 for $699.99, protection ends Jan 18, 2027).

- `.github/workflows/price-check.yml` runs `check_price.py` three times a day.
- Every check is logged to `data/price_log.csv`.
- If the price drops below $699.99, a GitHub issue labelled `price-drop` is opened
  (GitHub emails you). A new issue is only opened for a new lowest price.
