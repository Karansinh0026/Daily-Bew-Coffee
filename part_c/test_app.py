# Tests for search, flags and suggested replies. Run from part_c/:  python -m unittest -v
import csv, os, re, tempfile, unittest
from datetime import datetime

import app

ORDER_FIELDS = ["order_id", "customer_phone", "customer_name", "created_at", "status",
                "courier", "awb", "pincode", "items", "total"]
TICKET_FIELDS = ["ticket_id", "customer_phone", "created_at", "channel", "message", "status"]

# Small fixture, so every expected answer is known exactly. As of 2026-11-20 10:00 the 7-day
# cutoff is 2026-11-13 10:00.
AS_OF = datetime(2026, 11, 20, 10, 0)
ORDERS = [
    ["DB00001", "9000000001", "Asha R", "2026-11-01T09:00:00", "delivered", "BlueDart", "BD000001", "560034", "Beans 250g x1", "399"],
    ["DB00002", "9000000001", "Asha R", "2026-11-10T09:00:00", "shipped", "Delhivery", "DL000002", "560034", "Cold Brew 6-pack x1", "540"],
    ["DB00003", "9000000001", "Asha R", "2026-11-15T09:00:00", "packed", "", "", "560034", "Instant Coffee x1", "249"],
    ["DB00004", "9000000002", "Rohit K", "2026-11-13T10:00:00", "shipped", "DTDC", "DT000004", "400050", "Beans 250g x2", "798"],     # exactly 7 days
    ["DB00005", "9000000002", "Rohit K", "2026-11-13T09:59:00", "shipped", "DTDC", "DT000005", "400050", "Beans 250g x1", "399"],     # 7 days + 1 min
    ["DB00006", "9000000003", "Meera S", "2026-10-01T09:00:00", "returned", "Delhivery", "DL000006", "110017", "Cold Brew 6-pack x1", "540"],
]
TICKETS = [
    ["T1", "9000000001", "2026-11-18T10:00:00", "whatsapp", "where is my order??", "open"],
    ["T2", "9000000001", "2026-11-19T10:00:00", "email", "any update?", "open"],
    ["T3", "9000000001", "2026-11-02T10:00:00", "email", "thanks", "closed"],
    ["T4", "9000000002", "2026-11-19T11:00:00", "whatsapp", "order kab aayega?", "open"],
    ["T5", "9000000002", "2026-11-05T11:00:00", "email", "old issue", "closed"],
]

def write_csv(path, fields, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(fields)
        writer.writerows(rows)

class FixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.mkdtemp()
        orders_csv, tickets_csv = os.path.join(tmp, "orders.csv"), os.path.join(tmp, "tickets.csv")
        write_csv(orders_csv, ORDER_FIELDS, ORDERS)
        write_csv(tickets_csv, TICKET_FIELDS, TICKETS)
        cls.db = app.build_db(orders_csv, tickets_csv)

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def search(self, query):
        phone, _ = app.find_customer_phone(self.db, query)
        return [o["order_id"] for o in app.customer_orders(self.db, phone)] if phone else []

    # --- search ---
    def test_search_by_phone_returns_all_orders_newest_first(self):
        self.assertEqual(self.search("9000000001"), ["DB00003", "DB00002", "DB00001"])

    def test_search_by_phone_with_country_code_and_spaces(self):
        self.assertEqual(self.search("+91 90000 00001"), ["DB00003", "DB00002", "DB00001"])

    def test_search_by_order_id_returns_the_whole_customer(self):
        self.assertEqual(self.search("db00002"), ["DB00003", "DB00002", "DB00001"])  # lower case works too
        self.assertEqual(app.find_customer_phone(self.db, "DB00002"), ("9000000001", "order ID"))

    def test_search_by_awb(self):
        self.assertEqual(app.find_customer_phone(self.db, "DT000005"), ("9000000002", "AWB"))
        self.assertEqual(self.search("DT000005"), ["DB00004", "DB00005"])

    def test_unknown_query_finds_nothing(self):
        self.assertEqual(app.find_customer_phone(self.db, "XYZ123"), (None, None))
        self.assertEqual(self.search("9999999999"), [])  # looks like a phone, but has no orders

    def test_latest_order(self):
        self.assertEqual(app.latest_order(self.db, "9000000001")["order_id"], "DB00003")
        self.assertIsNone(app.latest_order(self.db, "9999999999"))

    def test_searches_use_the_indexes(self):
        def plan(sql, arg):
            return " ".join(r[3] for r in self.db.execute("EXPLAIN QUERY PLAN " + sql, (arg,)))
        self.assertIn("idx_orders_phone_created", plan(
            "SELECT * FROM orders WHERE customer_phone = ? ORDER BY created_at DESC", "9000000001"))
        self.assertIn("idx_orders_awb", plan("SELECT * FROM orders WHERE awb = ?", "DT000005"))
        self.assertIn("sqlite_autoindex_orders_1", plan("SELECT * FROM orders WHERE order_id = ?", "DB00002"))

    # --- flags ---
    def test_overdue_flag_and_its_7_day_boundary(self):
        overdue = [o["order_id"] for o in app.overdue_orders(self.db, AS_OF)]
        # DB00002: shipped 10 days ago -> flagged. DB00005: 7 days + 1 min -> flagged.
        # DB00004: exactly 7 days -> not "more than 7". Delivered/packed/returned never.
        self.assertEqual(overdue, ["DB00002", "DB00005"])

    def test_is_overdue_matches_the_query(self):
        all_orders = self.db.execute("SELECT * FROM orders").fetchall()
        self.assertEqual({o["order_id"] for o in all_orders if app.is_overdue(o, AS_OF)},
                         {o["order_id"] for o in app.overdue_orders(self.db, AS_OF)})

    def test_as_of_date_changes_the_flag(self):
        earlier = datetime(2026, 11, 15, 10, 0)  # cutoff 2026-11-08: nothing shipped that early
        self.assertEqual(app.overdue_orders(self.db, earlier), [])

    def test_customers_with_more_than_one_open_ticket(self):
        # Asha: 2 open + 1 closed -> flagged. Rohit: 1 open + 1 closed -> not flagged.
        self.assertEqual(app.repeat_open_ticket_customers(self.db), [("9000000001", 2)])

    def test_open_tickets_oldest_first(self):
        self.assertEqual([t["ticket_id"] for t in app.open_tickets(self.db)], ["T1", "T2", "T4"])

    # --- suggested replies ---
    def test_replies_never_promise_refunds_or_dates(self):
        banned = re.compile(r"refund|tomorrow|today|within|\bdays?\b|guarantee|\d{1,2} (nov|dec)", re.I)
        orders = self.db.execute("SELECT * FROM orders").fetchall()
        for reply in [app.suggested_reply(o, AS_OF) for o in orders] + [app.suggested_reply(None, AS_OF)]:
            self.assertNotRegex(reply, banned)

    def test_reply_depends_on_status(self):
        get = lambda oid: self.db.execute("SELECT * FROM orders WHERE order_id = ?", (oid,)).fetchone()
        self.assertIn("is packed", app.suggested_reply(get("DB00003"), AS_OF))
        self.assertIn("DL000002", app.suggested_reply(get("DB00002"), AS_OF))          # shipped: shares AWB
        self.assertIn("longer than usual", app.suggested_reply(get("DB00002"), AS_OF))  # and it's overdue
        self.assertNotIn("longer than usual", app.suggested_reply(get("DB00004"), AS_OF))
        self.assertIn("was delivered", app.suggested_reply(get("DB00001"), AS_OF))
        self.assertIn("returned to us", app.suggested_reply(get("DB00006"), AS_OF))
        self.assertIn("order ID", app.suggested_reply(None, AS_OF))

class GeneratedDataTests(unittest.TestCase):
    """Checks on the real data/*.csv written by grow_data.py."""
    @classmethod
    def setUpClass(cls):
        with open(app.ORDERS_CSV, encoding="utf-8", newline="") as f:
            cls.orders = list(csv.DictReader(f))
        with open(app.TICKETS_CSV, encoding="utf-8", newline="") as f:
            cls.tickets = list(csv.DictReader(f))
        cls.db = app.build_db()

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def test_about_1000_orders_with_unique_ids_and_awbs(self):
        self.assertEqual(len(self.orders), 1000)
        self.assertEqual(len({o["order_id"] for o in self.orders}), 1000)
        awbs = [o["awb"] for o in self.orders if o["awb"]]
        self.assertEqual(len(set(awbs)), len(awbs))
        self.assertTrue(all(o["status"] in ("packed", "shipped", "delivered", "returned") for o in self.orders))
        self.assertTrue(all(not o["awb"] for o in self.orders if o["status"] == "packed"))

    def test_given_rows_are_kept_unchanged(self):
        # Copied from the assignment PDF on purpose (not imported from grow_data.py, which would
        # rerun the generator), so this is an independent check.
        given_orders = [
            ["DB10231", "9876500011", "Asha R", "2026-11-20T10:12:00", "shipped", "Delhivery", "DL883201", "560034", "Cold Brew 6-pack x1", "540"],
            ["DB10232", "9876500022", "Rohit K", "2026-11-21T14:40:00", "delivered", "BlueDart", "BD772110", "400050", "Beans 250g x2", "798"],
            ["DB10233", "9876500011", "Asha R", "2026-11-25T09:05:00", "packed", "", "", "560034", "Instant Coffee x3", "747"],
            ["DB10234", "9876500033", "Meera S", "2026-11-18T18:22:00", "returned", "Delhivery", "DL883355", "110017", "Cold Brew 6-pack x1", "540"],
        ]
        given_tickets = [
            ["T501", "9876500011", "2026-11-26T11:00:00", "whatsapp", "where is my order??", "open"],
            ["T502", "9876500033", "2026-11-26T12:30:00", "email", "I never got my coffee, refund please", "open"],
        ]
        by_id = {o["order_id"]: o for o in self.orders}
        for row in given_orders:
            self.assertEqual(by_id[row[0]], dict(zip(ORDER_FIELDS, row)))
        t_by_id = {t["ticket_id"]: t for t in self.tickets}
        for row in given_tickets:
            self.assertEqual(t_by_id[row[0]], dict(zip(TICKET_FIELDS, row)))

    def test_flags_have_something_to_show_at_the_snapshot(self):
        snapshot = app.data_snapshot(self.db)
        self.assertGreater(len(app.overdue_orders(self.db, snapshot)), 0)
        self.assertGreater(len(app.repeat_open_ticket_customers(self.db)), 0)

if __name__ == "__main__":
    unittest.main()
