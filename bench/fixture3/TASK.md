# Task: make the invoicer correct about money, then extend it

The package `invoicer/` (models, pricing, discounts, storage, report, cli) uses floats for money and has
several bugs. Do all of the following. All tests must pass: `python3 -m unittest discover -s tests`.
Do not change the tests.

## Refactor
1. Create `invoicer/money.py` with `to_money(x) -> Decimal` (accepts int, float, str or Decimal; floats are
   converted through `str()`; result quantized to 0.01 with ROUND_HALF_UP) and `fmt(m) -> str` (`"12.30"`).
   All money in the package (prices, line totals, subtotal, discount, tax, total) is `Decimal`.
   No `round(` and no `%.2f` anywhere in `invoicer/` except `money.py`.

## Bugs
2. The discount is applied after tax. It must reduce the amount before tax:
   `subtotal = sum(line totals)`, `discount(inv) = to_money(subtotal * pct / 100)`,
   tax per category = `to_money(category_subtotal * (100 - pct) / 100 * rate)`, `tax(inv)` = sum of those,
   `total = subtotal - discount + tax`.
3. `csv_export` breaks on names with commas or quotes. Use the `csv` module.
   Columns: `id,customer,item,qty,price,category`, price as `fmt()`. Lines end with `\n`.
4. After deleting the last invoice from the file, the next one reuses its id. Ids must be unique forever.

## Features
5. Per-category tax: `Invoice.tax_rates` (dict category -> rate); categories not listed use `Invoice.tax_rate`
   (default `Decimal("0.20")`).
6. Storage format v2: `{"version": 2, "next_id": N, "invoices": [...]}` with money saved as strings.
   Old v1 files (a bare list, float prices, no next_id) must still load; then next_id = max id + 1.
   `Store.remove(id)` deletes an invoice.
7. Due dates: `Invoice.due` (ISO date string or None). CLI: `new --due YYYY-MM-DD` (invalid date -> exit 2 via argparse),
   `pay ID`, `list --overdue --today YYYY-MM-DD` (unpaid invoices with due before today; `--today` defaults to the real date).
   `show`/`pay` with an unknown id print `no invoice <id>` and return 1.
8. Coupons: `new --coupon CODE` sets the discount from `discounts.COUPONS`; unknown code prints
   `unknown coupon CODE` and returns 1, nothing is saved.
9. `summary --by-customer` prints one line per customer `"<customer> <total>"`, sorted by total descending, then name.

Output formats are pinned by the tests; read them.
