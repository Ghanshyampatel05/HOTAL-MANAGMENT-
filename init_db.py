"""
init_db.py - creates the MySQL database, tables, admin login and demo data.

Usage:
    python init_db.py            # create everything if it does not exist
    python init_db.py --reset    # DROP the database and rebuild from scratch

Before running, put your MySQL root password in config.py.
"""
import argparse
import os
import sys
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP

import mysql.connector
from werkzeug.security import generate_password_hash

import config

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SCHEMA_FILE = os.path.join(BASE_DIR, "database", "schema.sql")

GST_SMALL = Decimal("0.12")
GST_LARGE = Decimal("0.18")
GST_LIMIT = Decimal("7500.00")


def server_connection():
    """Connect to MySQL without selecting a database."""
    return mysql.connector.connect(
        host=config.DB_HOST,
        user=config.DB_USER,
        password=config.DB_PASSWORD,
    )


def split_statements(sql_text):
    """Very small SQL splitter: removes -- comments and splits on semicolons."""
    cleaned = []
    for line in sql_text.splitlines():
        if line.strip().startswith("--") or line.strip() == "":
            continue
        cleaned.append(line)
    body = "\n".join(cleaned)
    return [stmt.strip() for stmt in body.split(";") if stmt.strip()]


def bill_total(rate, nights, extra=0):
    subtotal = Decimal(rate) * nights + Decimal(extra)
    gst_rate = GST_SMALL if Decimal(rate) <= GST_LIMIT else GST_LARGE
    gst = (subtotal * gst_rate).quantize(Decimal("0.01"), ROUND_HALF_UP)
    return (subtotal + gst).quantize(Decimal("0.01"))


def create_tables(cur):
    with open(SCHEMA_FILE, encoding="utf-8") as fh:
        sql_text = fh.read()
    for statement in split_statements(sql_text):
        cur.execute(statement)


def seed(cur):
    # ---------- admin login ----------
    cur.execute("SELECT COUNT(*) FROM users")
    if cur.fetchone()[0] == 0:
        cur.execute(
            "INSERT INTO users (username, password_hash, full_name, role) VALUES (%s, %s, %s, %s)",
            ("admin", generate_password_hash("admin123"), "Front Desk Manager", "admin"),
        )
        print("  + admin login created  (admin / admin123)")

    # ---------- rooms ----------
    cur.execute("SELECT COUNT(*) FROM rooms")
    if cur.fetchone()[0] == 0:
        rooms = [
            ("101", "Standard AC", 1500, 2, 1, "Cozy AC room with free Wi-Fi, LED TV and tea/coffee kit."),
            ("102", "Standard AC", 1500, 2, 1, "Quiet room facing the courtyard, ideal for solo travellers."),
            ("103", "Standard AC", 1500, 2, 1, "Twin-bed AC room with work desk and hot water."),
            ("104", "Standard AC", 1500, 2, 1, "Budget-friendly AC room with free parking."),
            ("105", "Standard AC", 1500, 2, 1, "AC room with extra mattress option for a third guest."),
            ("106", "Standard AC", 1500, 2, 1, "Corner room with morning sunlight and city view."),
            ("201", "Deluxe King", 2200, 3, 2, "King-size bed, split AC and complimentary veg breakfast."),
            ("202", "Deluxe King", 2200, 3, 2, "Spacious deluxe room with sitting area and smart TV."),
            ("203", "Deluxe King", 2200, 3, 2, "Deluxe room with balcony overlooking Nagalpur Road."),
            ("204", "Deluxe King", 2200, 3, 2, "Deluxe room with king bed and rain shower."),
            ("205", "Deluxe King", 2200, 3, 2, "Deluxe room close to the restaurant, ideal for families."),
            ("206", "Deluxe King", 2200, 3, 2, "Top-floor deluxe room with quiet corridor."),
            ("301", "Family Suite", 3400, 4, 3, "Two-room suite with king bed, sofa bed and dining nook."),
            ("302", "Family Suite", 3400, 4, 3, "Family suite with two beds and a private sitting area."),
            ("303", "Family Suite", 3400, 4, 3, "Large suite for families, with extra mattress on request."),
            ("304", "Executive Room", 2800, 2, 3, "Executive room with work desk, minibar and premium linen."),
            ("305", "Executive Room", 2800, 2, 3, "Executive room with city view and early check-in option."),
            ("306", "Executive Room", 2800, 2, 3, "Quiet executive room with reading corner."),
        ]
        cur.executemany(
            """INSERT INTO rooms (room_no, room_type, price_per_night, capacity, floor, description)
               VALUES (%s, %s, %s, %s, %s, %s)""",
            rooms,
        )
        print(f"  + {len(rooms)} rooms created")

    # ---------- demo guests & bookings ----------
    cur.execute("SELECT COUNT(*) FROM bookings")
    if cur.fetchone()[0] == 0:
        today = date.today()

        guests = [
            ("Aarav Patel", "9876543210", "aarav.patel@example.com", "Satellite, Ahmedabad", "Aadhaar"),
            ("Meera Shah", "9825012345", "meera.shah@example.com", "Paldi, Ahmedabad", "Driving Licence"),
            ("Rohan Desai", "9909123456", "rohan.desai@example.com", "Vijapur Road, Mehsana", "Aadhaar"),
            ("Kavita Joshi", "9879012345", "kavita.joshi@example.com", "Patan, Gujarat", "Passport"),
            ("Imran Shaikh", "9725012345", "imran.shaikh@example.com", "Kalol, Gandhinagar", "Aadhaar"),
            ("Nisha Trivedi", "9824012345", "nisha.trivedi@example.com", "Nagalpur, Mehsana", "Voter ID"),
        ]
        guest_ids = []
        for guest in guests:
            cur.execute(
                """INSERT INTO guests (name, phone, email, address, id_proof)
                   VALUES (%s, %s, %s, %s, %s)""",
                guest,
            )
            guest_ids.append(cur.lastrowid)

        # guest_index, room_no, check_in, check_out, status, extra, method
        demo = [
            (0, "201", today - timedelta(days=1), today + timedelta(days=1), "Checked-in", 0, None),
            (1, "102", today, today + timedelta(days=2), "Confirmed", 0, None),
            (2, "103", today + timedelta(days=3), today + timedelta(days=5), "Enquiry", 0, None),
            (3, "301", today - timedelta(days=6), today - timedelta(days=4), "Checked-out", 250, "Cash"),
            (4, "104", today - timedelta(days=2), today - timedelta(days=1), "Cancelled", 0, None),
            (5, "202", today - timedelta(days=3), today - timedelta(days=1), "Checked-out", 0, "UPI"),
        ]

        room_ids, room_rates = {}, {}
        cur.execute("SELECT id, room_no, price_per_night FROM rooms")
        for room_id, room_no, price in cur.fetchall():
            room_ids[room_no] = room_id
            room_rates[room_no] = Decimal(price)

        for idx, room_no, check_in, check_out, status, extra, method in demo:
            nights = (check_out - check_in).days
            rate = room_rates[room_no]
            total = bill_total(rate, nights, extra) if status == "Checked-out" else Decimal("0.00")
            cur.execute(
                """INSERT INTO bookings
                   (guest_id, room_id, check_in, check_out, adults, room_rate, extra_charges,
                    total_amount, status, notes)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                (guest_ids[idx], room_ids[room_no], check_in, check_out, 2, rate, extra,
                 total, status, None),
            )
            if method:
                cur.execute(
                    "INSERT INTO payments (booking_id, amount, method) VALUES (%s, %s, %s)",
                    (cur.lastrowid, total, method),
                )

        # room 201 is currently occupied
        cur.execute("UPDATE rooms SET status = 'Occupied' WHERE room_no = '201'")
        print(f"  + {len(guests)} demo guests and {len(demo)} demo bookings created")


def main():
    parser = argparse.ArgumentParser(description="Create the Hotel Tulsi database.")
    parser.add_argument("--reset", action="store_true", help="drop the database first")
    args = parser.parse_args()

    try:
        conn = server_connection()
    except mysql.connector.Error as exc:
        print("\n[ERROR] Could not connect to MySQL.")
        print("        Details:", exc)
        print("        1) Check the MySQL80 service is running.")
        print("        2) Put your MySQL root password in config.py (DB_PASSWORD).")
        sys.exit(1)

    cur = conn.cursor(buffered=True)
    try:
        if args.reset:
            cur.execute(f"DROP DATABASE IF EXISTS {config.DB_NAME}")
            print("Old database dropped.")

        create_tables(cur)
        conn.commit()
        cur.execute(f"USE {config.DB_NAME}")
        seed(cur)
        conn.commit()
    finally:
        cur.close()
        conn.close()

    print("\nDatabase ready:", config.DB_NAME)
    print("Admin login  : admin / admin123")
    print("Now run     : python app.py")


if __name__ == "__main__":
    main()
