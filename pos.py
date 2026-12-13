#!/usr/bin/env python3
"""Sidewalk Stories POS: a tiny point-of-sale for a one-person business.

Run it with:  python3 pos.py
Everything is saved in a data/ folder next to this file:
  - inventory.json : your items and stock
  - sales.csv      : one row per item sold, opens in any spreadsheet
"""

import csv
import json
import os
from datetime import datetime, date

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
INVENTORY_FILE = os.path.join(DATA_DIR, "inventory.json")
SALES_FILE = os.path.join(DATA_DIR, "sales.csv")
SALES_HEADER = [
    "sale_id", "timestamp", "sku", "name", "qty",
    "unit_price", "line_total", "sale_total",
]
LOW_STOCK_DEFAULT = 3

JOURNAL = []


def add_journal_entry(sale_id, now, cart, total):
    parts = [f"{l['qty']}x {l['name']} ({money(l['line_total'])})" for l in cart]
    units = sum(l["qty"] for l in cart)
    JOURNAL.append((now.isoformat(timespec="seconds"), sale_id, parts, total, units))


def load_journal_today(sales):
    today = date.today().isoformat()
    by_sale = {}
    for r in sales:
        if not r["timestamp"].startswith(today):
            continue
        by_sale.setdefault(r["sale_id"], []).append(r)
    for sid, rows in by_sale.items():
        ts = min(r["timestamp"] for r in rows)
        parts = [
            f"{int(r['qty'])}x {r['name']} ({money(int(r['line_total']))})"
            for r in rows
        ]
        total = int(rows[0]["sale_total"])
        units = sum(int(r["qty"]) for r in rows)
        JOURNAL.append((ts, sid, parts, total, units))
    JOURNAL.sort()


def print_journal():
    print(f"\n----- DAY JOURNAL {date.today().isoformat()} -----")
    if not JOURNAL:
        print("(no sales yet today)")
        return
    total = 0
    units = 0
    for ts, sid, parts, t, u in JOURNAL:
        print(f"{ts[11:16]}  {' + '.join(parts)} = {money(t)}  [{sid}]")
        total += t
        units += u
    print(f"Day total: {money(total)}  ({len(JOURNAL)} sales, {units} items)")
    print("Select and copy the lines above to keep your records.")


def money(cents):
    return f"${cents / 100:.2f}"


def parse_money(text):
    t = text.strip().lstrip("$").replace(",", "")
    cents = round(float(t) * 100)
    if cents < 0:
        raise ValueError("negative")
    return cents


def load_inventory():
    if not os.path.exists(INVENTORY_FILE):
        return {"items": [], "next_id": 1}
    with open(INVENTORY_FILE, encoding="utf-8") as f:
        return json.load(f)


def save_inventory(inv):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(INVENTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(inv, f, indent=2, ensure_ascii=False)


def load_sales():
    if not os.path.exists(SALES_FILE):
        return []
    with open(SALES_FILE, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def append_sale_rows(rows):
    os.makedirs(DATA_DIR, exist_ok=True)
    exists = os.path.exists(SALES_FILE)
    with open(SALES_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=SALES_HEADER)
        if not exists:
            writer.writeheader()
        writer.writerows(rows)


def find_items(inv, term):
    t = term.strip().lower()
    exact = [i for i in inv["items"] if i["sku"].lower() == t]
    if exact:
        return exact
    return [
        i for i in inv["items"]
        if t in i["name"].lower() or t in i["sku"].lower()
    ]


def pick_item(inv, purpose):
    for _ in range(3):
        term = ask(f"{purpose} (SKU or name): ")
        matches = find_items(inv, term)
        if len(matches) == 1:
            return matches[0]
        if len(matches) > 1:
            for n, i in enumerate(matches, 1):
                print(f"  {n}) [{i['sku']}] {i['name']}")
            idx = ask_int("Which one: ", minv=1)
            if 1 <= idx <= len(matches):
                return matches[idx - 1]
            continue
        print("No match. Try again.")
    return None


def ask(prompt):
    while True:
        raw = input(prompt).strip()
        if raw:
            return raw
        print("  Please enter a value.")


def ask_money(prompt):
    while True:
        try:
            return parse_money(ask(prompt))
        except (ValueError, OverflowError):
            print("  Enter an amount like 2.50")


def ask_int(prompt, minv=0):
    while True:
        try:
            n = int(ask(prompt))
            if n >= minv:
                return n
        except ValueError:
            pass
        print(f"  Enter a whole number >= {minv}.")


def next_sale_id(today_str, sales):
    seq = 0
    for row in sales:
        if row["timestamp"].startswith(today_str):
            try:
                seq = max(seq, int(row["sale_id"].split("-")[-1]))
            except ValueError:
                pass
    return f"{today_str.replace('-', '')}-{seq + 1:03d}"


def cmd_add_item(inv):
    print("\n-- Add item --")
    name = ask("Name of the story/item: ")
    if find_items(inv, name):
        sure = input("An item with a similar name exists. Add anyway? [y/N]: ").strip().lower()
        if sure != "y":
            return
    price = ask_money("Price per copy (e.g. 2.50): ")
    qty = ask_int("How many copies do you have: ", minv=0)
    sku_raw = input("SKU or short code (blank = auto): ").strip()
    if sku_raw:
        if any(i["sku"].lower() == sku_raw.lower() for i in inv["items"]):
            print("That SKU is already taken.")
            return
        sku = sku_raw
    else:
        sku = str(inv["next_id"])
        while any(i["sku"] == sku for i in inv["items"]):
            inv["next_id"] += 1
            sku = str(inv["next_id"])
        inv["next_id"] = int(sku) + 1
    inv["items"].append({"sku": sku, "name": name, "price_cents": price, "qty": qty})
    save_inventory(inv)
    print(f"Added '{name}' [{sku}] at {money(price)} with {qty} in stock.")


def cmd_list_items(inv):
    if not inv["items"]:
        print("\nNo items yet. Choose 'Add item' first.")
        return
    print(f"\n{'SKU':<10} {'Name':<32} {'Price':>8} {'Stock':>6}")
    print("-" * 60)
    for i in sorted(inv["items"], key=lambda x: x["sku"]):
        flag = "  LOW" if i["qty"] <= LOW_STOCK_DEFAULT else ""
        print(f"{i['sku']:<10} {i['name'][:32]:<32} {money(i['price_cents']):>8} {i['qty']:>6}{flag}")


def cmd_update_item(inv):
    if not inv["items"]:
        print("\nNo items yet.")
        return
    item = pick_item(inv, "Item to update")
    if item is None:
        return
    print(f"\n  [{item['sku']}] {item['name']} — {money(item['price_cents'])}, {item['qty']} in stock")
    print("1) Rename  2) Change price  3) Add stock  4) Set stock")
    choice = input("What to change: ").strip()
    if choice == "1":
        item["name"] = ask("New name: ")
    elif choice == "2":
        item["price_cents"] = ask_money("New price per copy: ")
    elif choice == "3":
        item["qty"] += ask_int("How many copies to add: ", minv=1)
    elif choice == "4":
        item["qty"] = ask_int("New stock count: ", minv=0)
    else:
        print("Nothing changed.")
        return
    save_inventory(inv)
    print("Updated.")


def cmd_delete_item(inv):
    if not inv["items"]:
        print("\nNo items yet.")
        return
    item = pick_item(inv, "Item to delete")
    if item is None:
        return
    if input(f"Delete '{item['name']}'? [y/N]: ").strip().lower() == "y":
        inv["items"].remove(item)
        save_inventory(inv)
        print("Deleted. Past sales keep their record.")


def cmd_sell(inv):
    if not inv["items"]:
        print("\nNo items in inventory yet. Add an item first.")
        return
    print("\n-- New sale -- (type 'done' to finish, 'cancel' to abort)")
    cart = []
    total = 0
    while True:
        raw = input("Item: ").strip()
        if raw.lower() in ("done", "d", ""):
            break
        if raw.lower() == "cancel":
            print("Sale cancelled.")
            return
        matches = find_items(inv, raw)
        if len(matches) > 1:
            for n, i in enumerate(matches, 1):
                print(f"  {n}) [{i['sku']}] {i['name']} — {money(i['price_cents'])}, {i['qty']} left")
            idx = ask_int("Which one: ", minv=1)
            if not (1 <= idx <= len(matches)):
                continue
            item = matches[idx - 1]
        elif len(matches) == 1:
            item = matches[0]
        else:
            print("  No match.")
            continue
        in_cart = sum(l["qty"] for l in cart if l["sku"] == item["sku"])
        available = item["qty"] - in_cart
        if available <= 0:
            print(f"  '{item['name']}' is out of stock.")
            continue
        qty = ask_int(f"  Quantity (up to {available}): ", minv=1)
        if qty > available:
            print(f"  Only {available} left.")
            continue
        line = {
            "sku": item["sku"],
            "name": item["name"],
            "qty": qty,
            "unit_price": item["price_cents"],
            "line_total": qty * item["price_cents"],
        }
        cart.append(line)
        total += line["line_total"]
        print(f"  {qty} x {item['name']} = {money(line['line_total'])}  (running total {money(total)})")

    if not cart:
        print("Empty sale — nothing recorded.")
        return

    print("\n  --- Receipt ---")
    for l in cart:
        print(f"  {l['qty']} x {l['name'][:26]:<26} {money(l['line_total']):>8}")
    print(f"  {'TOTAL':<30} {money(total):>8}")
    if input("Record this sale? [Y/n]: ").strip().lower() in ("n", "no"):
        print("Sale cancelled.")
        return

    now = datetime.now()
    sale_id = next_sale_id(date.today().isoformat(), load_sales())
    rows = [
        {
            "sale_id": sale_id,
            "timestamp": now.isoformat(timespec="seconds"),
            "sku": l["sku"],
            "name": l["name"],
            "qty": l["qty"],
            "unit_price": l["unit_price"],
            "line_total": l["line_total"],
            "sale_total": total,
        }
        for l in cart
    ]
    append_sale_rows(rows)
    for l in cart:
        item = next(i for i in inv["items"] if i["sku"] == l["sku"])
        item["qty"] -= l["qty"]
    save_inventory(inv)
    print(f"Recorded sale {sale_id} for {money(total)}.")
    for l in cart:
        item = next(i for i in inv["items"] if i["sku"] == l["sku"])
        if item["qty"] <= LOW_STOCK_DEFAULT:
            print(f"  Low stock: '{item['name']}' has {item['qty']} left.")
    add_journal_entry(sale_id, now, cart, total)


def cmd_report(sales, label, today_only):
    rows = sales
    if today_only:
        today = date.today().isoformat()
        rows = [r for r in sales if r["timestamp"].startswith(today)]
    print(f"\n-- Sales report: {label} --")
    if not rows:
        print("No sales recorded.")
        return
    n_sales = len({r["sale_id"] for r in rows})
    units = sum(int(r["qty"]) for r in rows)
    revenue = sum({r["sale_id"]: int(r["sale_total"]) for r in rows}.values())
    print(f"Sales: {n_sales}   Items sold: {units}   Revenue: {money(revenue)}")
    print(f"\n{'SKU':<10} {'Name':<32} {'Qty':>5} {'Revenue':>10}")
    print("-" * 60)
    per_item = {}
    for r in rows:
        key = (r["sku"], r["name"])
        u, rev = per_item.get(key, (0, 0))
        per_item[key] = (u + int(r["qty"]), rev + int(r["line_total"]))
    for (sku, name), (u, rev) in sorted(per_item.items(), key=lambda kv: -kv[1][1]):
        print(f"{sku:<10} {name[:32]:<32} {u:>5} {money(rev):>10}")


MENU = """
--- Sidewalk Stories POS ---
1) Add item
2) List inventory
3) Update item
4) Delete item
5) New sale
6) Report: today
7) Report: all time
8) Day journal (copyable)
q) Quit
"""


def main():
    inv = load_inventory()
    load_journal_today(load_sales())
    if not inv["items"]:
        print("Welcome! Start by adding your first item (option 1).")
    while True:
        print(MENU)
        choice = input("Choose: ").strip().lower()
        if choice == "1":
            cmd_add_item(inv)
        elif choice == "2":
            cmd_list_items(inv)
        elif choice == "3":
            cmd_update_item(inv)
        elif choice == "4":
            cmd_delete_item(inv)
        elif choice == "5":
            cmd_sell(inv)
        elif choice == "6":
            cmd_report(load_sales(), "today", True)
        elif choice == "7":
            cmd_report(load_sales(), "all time", False)
        elif choice == "8":
            print_journal()
        elif choice in ("q", "quit", "exit"):
            if JOURNAL:
                print_journal()
            print("Good luck out there!")
            return
        else:
            print("Pick a number from the menu.")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nGoodbye!")
