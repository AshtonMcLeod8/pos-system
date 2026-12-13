# Sidewalk Stories POS

A tiny point-of-sale program for a one-person business. No installation,
no accounts, no internet needed — just Python 3.

## Run it

```bash
python3 pos.py
```

Works on any computer with Python 3 (Linux, Mac, Windows). All data is
saved in a `data/` folder next to `pos.py`:

- `inventory.json` — your items and stock
- `sales.csv` — every item sold, one row per line; opens in Excel, Google
  Sheets, or Numbers for bookkeeping and taxes

## What it does

| Menu option | What it does |
|---|---|
| 1) Add item | Add a story with a name, price, stock count, and optional SKU |
| 2) List inventory | See everything, with LOW flags when stock runs low (3 or fewer) |
| 3) Update item | Rename, change price, add stock, or set stock |
| 4) Delete item | Remove an item (past sales keep their record) |
| 5) New sale | Ring up a customer: search by name/SKU, build a cart, get a receipt; stock decreases automatically and the sale is logged |
| 6) Report: today | Today's sales count, units sold, revenue, and per-item breakdown |
| 7) Report: all time | Same, but since the beginning |
| 8) Day journal | A short list of every sale today — easy to select and copy into Notes |

## Using it on a website (no saving)

Some free in-browser Python sites (OnlineGDB, Programiz) can run this
program but **delete everything when you close the tab**. If you use one:

- Choose option **8) Day journal** (or quit with `q`) at the end of each
  selling day — it prints every sale so you can copy it into Notes or
  email it to yourself
- Do not count on inventory levels there; re-enter your stock when you
  start each session

## Good to know

- Prices can be typed as `2.50`, `$2.50`, or `2` — money is stored in
  cents so totals never drift.
- You can't sell more copies than you have in stock, and cancelling a
  sale records nothing.
- Sale IDs look like `20261213-001` (date + sequence number for the day).
- Backup by copying the `data/` folder somewhere safe (USB stick, cloud
  drive).
