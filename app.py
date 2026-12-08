"""
============================================================
HOTEL TULSI, MEHSANA - Hotel Management System
Class XII Computer Science Project
------------------------------------------------------------
Public website  +  booking enquiries  +  admin dashboard
Rooms  +  check-in / check-out  +  billing (GST)  +  reports
------------------------------------------------------------
Run:  python app.py   ->   http://127.0.0.1:5000
============================================================
"""
import csv
import io
import re
from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
from functools import wraps

import mysql.connector
from flask import (Flask, Response, abort, flash, redirect, render_template,
                   request, session, url_for)
from mysql.connector import Error
from werkzeug.security import check_password_hash

import config

# ------------------------------------------------------------
# App setup
# ------------------------------------------------------------
app = Flask(__name__)
app.secret_key = config.SECRET_KEY
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
)

DB_CONFIG = dict(
    host=config.DB_HOST,
    user=config.DB_USER,
    password=config.DB_PASSWORD,
    database=config.DB_NAME,
    autocommit=False,
)

HOTEL = dict(
    name=config.HOTEL_NAME,
    tagline=config.HOTEL_TAGLINE,
    address=config.HOTEL_ADDRESS,
    phone=config.HOTEL_PHONE,
    email=config.HOTEL_EMAIL,
    gstin=config.HOTEL_GSTIN,
)

DATE_FMT = "%Y-%m-%d"
PHONE_RE = re.compile(r"^[6-9]\d{9}$")
BOOKING_STATUSES = ["Enquiry", "Confirmed", "Checked-in", "Checked-out", "Cancelled"]
ROOM_STATUSES = ["Available", "Occupied", "Maintenance"]
PAY_METHODS = ["Cash", "UPI", "Card"]
GST_SMALL = Decimal("0.12")
GST_LARGE = Decimal("0.18")
GST_LIMIT = Decimal("7500.00")

BOOKING_SELECT = """
    SELECT b.*, g.name AS guest_name, g.phone AS guest_phone,
           g.email AS guest_email, g.address AS guest_address,
           g.id_proof AS guest_id_proof,
           r.room_no, r.room_type, r.price_per_night, r.floor
    FROM bookings b
    JOIN guests g ON g.id = b.guest_id
    JOIN rooms  r ON r.id = b.room_id
"""


# ------------------------------------------------------------
# Small database helpers
# ------------------------------------------------------------
def get_db():
    return mysql.connector.connect(**DB_CONFIG)


def db_all(sql, params=()):
    db = get_db()
    try:
        cur = db.cursor(dictionary=True)
        cur.execute(sql, params)
        rows = cur.fetchall()
        cur.close()
        return rows
    finally:
        db.close()


def db_one(sql, params=()):
    rows = db_all(sql, params)
    return rows[0] if rows else None


def db_run(sql, params=()):
    db = get_db()
    try:
        cur = db.cursor()
        cur.execute(sql, params)
        db.commit()
        new_id = cur.lastrowid
        cur.close()
        return new_id
    except Error:
        db.rollback()
        raise
    finally:
        db.close()


def scalar(sql, params=()):
    row = db_one(sql, params)
    return list(row.values())[0] if row else 0


def decimal_of(value):
    try:
        return Decimal(str(value))
    except Exception:
        return Decimal("0")


def parse_date(value, fallback=None):
    try:
        return datetime.strptime(value, DATE_FMT).date()
    except (TypeError, ValueError):
        return fallback


def compute_bill(booking, extra=None):
    """Return a dict with the full bill breakdown for one booking."""
    check_in = booking["check_in"]
    check_out = booking["check_out"]
    if isinstance(check_in, str):
        check_in = parse_date(check_in)
    if isinstance(check_out, str):
        check_out = parse_date(check_out)

    nights = max((check_out - check_in).days, 0)
    rate = decimal_of(booking.get("room_rate") or booking.get("price_per_night") or 0)
    extra_value = decimal_of(booking.get("extra_charges") or 0) if extra is None else decimal_of(extra)

    room_total = (rate * nights).quantize(Decimal("0.01"))
    subtotal = (room_total + extra_value).quantize(Decimal("0.01"))
    gst_rate = GST_SMALL if rate <= GST_LIMIT else GST_LARGE
    gst = (subtotal * gst_rate).quantize(Decimal("0.01"), ROUND_HALF_UP)
    total = (subtotal + gst).quantize(Decimal("0.01"), ROUND_HALF_UP)

    return dict(
        nights=nights,
        rate=rate,
        room_total=room_total,
        extra=extra_value,
        subtotal=subtotal,
        gst_rate=(gst_rate * 100).quantize(Decimal("1")),
        gst=gst,
        total=total,
    )


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please sign in to open the staff panel.", "error")
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


# ------------------------------------------------------------
# Template helpers
# ------------------------------------------------------------
@app.template_filter("money")
def money_filter(value):
    return f"{decimal_of(value):,.2f}"


@app.template_filter("nice_date")
def nice_date_filter(value):
    if not value:
        return "-"
    if isinstance(value, str):
        value = parse_date(value, date.today())
    return value.strftime("%d %b %Y")


@app.template_filter("sleeps")
def sleeps_filter(value):
    return f"{value} night" if value == 1 else f"{value} nights"


app.jinja_env.globals.update(today=date.today, hotel=HOTEL)


@app.context_processor
def inject_nav_counts():
    """Small numbers shown next to the sidebar links."""
    if not session.get("user_id"):
        return {}
    try:
        return dict(
            nav_enquiries=scalar("SELECT COUNT(*) FROM bookings WHERE status = 'Enquiry'"),
        )
    except Error:
        return {}


# ------------------------------------------------------------
# PUBLIC WEBSITE
# ------------------------------------------------------------
@app.route("/")
def home():
    rooms, room_types, db_error = [], [], None
    try:
        rooms = db_all(
            "SELECT id, room_no, room_type, price_per_night, capacity, floor, description "
            "FROM rooms WHERE status = 'Available' ORDER BY price_per_night, room_no"
        )
        room_types = db_all(
            "SELECT room_type, COUNT(*) AS total, MIN(price_per_night) AS price "
            "FROM rooms WHERE status <> 'Maintenance' "
            "GROUP BY room_type ORDER BY price"
        )
    except Error as exc:
        print("Landing page DB error:", exc)
        db_error = ("The website could not reach the database. "
                    "Please run python init_db.py and check config.py.")

    return render_template(
        "landing.html",
        rooms=rooms,
        room_types=room_types,
        db_error=db_error,
        today_iso=date.today().isoformat(),
    )


@app.route("/book", methods=["POST"])
def book():
    form = request.form
    name = form.get("name", "").strip()
    phone = form.get("phone", "").strip()
    email = form.get("email", "").strip()
    room_type = form.get("room_type", "").strip()
    guests = form.get("guests", "1").strip()
    message = form.get("message", "").strip()[:255]

    errors = []
    if len(name) < 2:
        errors.append("Please enter your full name.")
    if not PHONE_RE.match(phone):
        errors.append("Please enter a valid 10-digit Indian mobile number.")
    if email and "@" not in email:
        errors.append("Please enter a valid email address.")
    if not room_type:
        errors.append("Please choose a room type.")

    try:
        check_in = datetime.strptime(form.get("check_in", ""), DATE_FMT).date()
        check_out = datetime.strptime(form.get("check_out", ""), DATE_FMT).date()
    except ValueError:
        check_in = check_out = None
        errors.append("Please choose valid check-in and check-out dates.")

    if check_in and check_out:
        if check_in < date.today():
            errors.append("Check-in date cannot be in the past.")
        if check_out <= check_in:
            errors.append("Check-out date must be after check-in.")
        if (check_out - check_in).days > 30:
            errors.append("Maximum stay is 30 nights. Please contact the front desk.")

    try:
        adults = max(1, min(int(guests), 10))
    except ValueError:
        adults = 1

    if errors:
        for error in errors:
            flash(error, "error")
        return redirect(url_for("home") + "#booking")

    try:
        room = db_one(
            """
            SELECT r.id, r.room_no, r.room_type, r.price_per_night
            FROM rooms r
            WHERE r.room_type = %s
              AND r.status = 'Available'
              AND NOT EXISTS (
                  SELECT 1 FROM bookings b
                  WHERE b.room_id = r.id
                    AND b.status IN ('Enquiry', 'Confirmed', 'Checked-in')
                    AND b.check_in < %s
                    AND b.check_out > %s
              )
            ORDER BY r.room_no
            LIMIT 1
            """,
            (room_type, check_out, check_in),
        )
        if not room:
            flash(
                f"Sorry, all {room_type} rooms are booked for the selected dates. "
                "Please try different dates or call the front desk.",
                "error",
            )
            return redirect(url_for("home") + "#booking")

        nights = (check_out - check_in).days
        guest = db_one("SELECT id FROM guests WHERE phone = %s ORDER BY id LIMIT 1", (phone,))
        if guest:
            guest_id = guest["id"]
            db_run("UPDATE guests SET name = %s, email = %s WHERE id = %s", (name, email, guest_id))
        else:
            guest_id = db_run(
                "INSERT INTO guests (name, phone, email) VALUES (%s, %s, %s)",
                (name, phone, email),
            )

        booking_id = db_run(
            """
            INSERT INTO bookings
                (guest_id, room_id, check_in, check_out, adults, room_rate,
                 total_amount, status, notes)
            VALUES (%s, %s, %s, %s, %s, %s, %s, 'Enquiry', %s)
            """,
            (guest_id, room["id"], check_in, check_out, adults,
             room["price_per_night"], room["price_per_night"] * nights, message),
        )
        flash(
            f"Thank you, {name}! Booking request #{booking_id} for {room['room_type']} "
            f"({nights} night{'s' if nights != 1 else ''}) has been received. "
            "Our front desk will confirm it shortly.",
            "success",
        )
    except Error as exc:
        print("Booking error:", exc)
        flash("Sorry, we could not save your request. Please try again or call us.", "error")

    return redirect(url_for("home") + "#booking")


# ------------------------------------------------------------
# STAFF LOGIN
# ------------------------------------------------------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("dashboard"))

    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        try:
            user = db_one("SELECT * FROM users WHERE username = %s", (username,))
            if user and check_password_hash(user["password_hash"], password):
                session.clear()
                session["user_id"] = user["id"]
                session["username"] = user["username"]
                session["full_name"] = user["full_name"]
                session["role"] = user["role"]
                flash(f"Welcome back, {user['full_name']}!", "success")
                nxt = request.form.get("next") or request.args.get("next", "")
                if nxt.startswith("/") and not nxt.startswith("//"):
                    return redirect(nxt)
                return redirect(url_for("dashboard"))
            error = "Invalid username or password."
        except Error as exc:
            print("Login DB error:", exc)
            error = "Database connection failed. Check that MySQL is running."
    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been signed out.", "success")
    return redirect(url_for("login"))


# ------------------------------------------------------------
# DASHBOARD
# ------------------------------------------------------------
@app.route("/dashboard")
@login_required
def dashboard():
    total_rooms = scalar("SELECT COUNT(*) FROM rooms")
    occupied = scalar("SELECT COUNT(*) FROM rooms WHERE status = 'Occupied'")
    stats = dict(
        total_rooms=total_rooms,
        available=scalar("SELECT COUNT(*) FROM rooms WHERE status = 'Available'"),
        occupied=occupied,
        maintenance=scalar("SELECT COUNT(*) FROM rooms WHERE status = 'Maintenance'"),
        arrivals=scalar("SELECT COUNT(*) FROM bookings WHERE status = 'Confirmed' AND check_in <= CURDATE()"),
        departures=scalar("SELECT COUNT(*) FROM bookings WHERE status = 'Checked-in' AND check_out <= CURDATE()"),
        enquiries=scalar("SELECT COUNT(*) FROM bookings WHERE status = 'Enquiry'"),
        revenue=scalar(
            "SELECT COALESCE(SUM(amount), 0) FROM payments "
            "WHERE YEAR(paid_at) = YEAR(CURDATE()) AND MONTH(paid_at) = MONTH(CURDATE())"
        ),
        occupancy=round(occupied / total_rooms * 100) if total_rooms else 0,
    )

    arrivals = db_all(
        BOOKING_SELECT + " WHERE b.status = 'Confirmed' AND b.check_in <= CURDATE() "
        "ORDER BY b.check_in LIMIT 6"
    )
    departures = db_all(
        BOOKING_SELECT + " WHERE b.status = 'Checked-in' AND b.check_out <= CURDATE() "
        "ORDER BY b.check_out LIMIT 6"
    )
    recent = db_all(
        BOOKING_SELECT + " ORDER BY b.created_at DESC, b.id DESC LIMIT 8"
    )

    return render_template(
        "dashboard.html",
        active="dashboard",
        stats=stats,
        arrivals=arrivals,
        departures=departures,
        recent=recent,
    )


# ------------------------------------------------------------
# BOOKINGS
# ------------------------------------------------------------
@app.route("/bookings")
@login_required
def bookings():
    status = request.args.get("status", "").strip()
    q = request.args.get("q", "").strip()

    sql = BOOKING_SELECT + " WHERE 1 = 1"
    params = []
    if status in BOOKING_STATUSES:
        sql += " AND b.status = %s"
        params.append(status)
    if q:
        sql += " AND (g.name LIKE %s OR g.phone LIKE %s OR CAST(b.id AS CHAR) = %s)"
        like = f"%{q}%"
        params.extend([like, like, q])
    sql += " ORDER BY b.created_at DESC, b.id DESC"

    rows = db_all(sql, tuple(params))
    counts = {row["status"]: row["c"] for row in db_all(
        "SELECT status, COUNT(*) AS c FROM bookings GROUP BY status"
    )}

    return render_template(
        "bookings.html",
        active="bookings",
        bookings=rows,
        status_filter=status,
        q=q,
        counts=counts,
        statuses=BOOKING_STATUSES,
    )


@app.route("/bookings/<int:bid>")
@login_required
def booking_detail(bid):
    booking = db_one(BOOKING_SELECT + " WHERE b.id = %s", (bid,))
    if not booking:
        abort(404)

    payments = db_all(
        "SELECT * FROM payments WHERE booking_id = %s ORDER BY id DESC", (bid,)
    )
    bill = compute_bill(booking)
    return render_template(
        "booking_detail.html",
        active="bookings",
        b=booking,
        bill=bill,
        payments=payments,
        methods=PAY_METHODS,
    )


@app.post("/bookings/<int:bid>/confirm")
@login_required
def confirm_booking(bid):
    booking = db_one("SELECT status FROM bookings WHERE id = %s", (bid,))
    if not booking:
        abort(404)
    if booking["status"] != "Enquiry":
        flash("Only new enquiries can be confirmed.", "error")
    else:
        db_run("UPDATE bookings SET status = 'Confirmed' WHERE id = %s", (bid,))
        flash(f"Booking #{bid} confirmed. The guest can now check in.", "success")
    return redirect(url_for("booking_detail", bid=bid))


@app.post("/bookings/<int:bid>/cancel")
@login_required
def cancel_booking(bid):
    booking = db_one("SELECT status FROM bookings WHERE id = %s", (bid,))
    if not booking:
        abort(404)
    if booking["status"] in ("Checked-in", "Checked-out"):
        flash("A checked-in or completed stay cannot be cancelled.", "error")
    else:
        db_run("UPDATE bookings SET status = 'Cancelled' WHERE id = %s", (bid,))
        flash(f"Booking #{bid} cancelled.", "success")
    return redirect(url_for("booking_detail", bid=bid))


@app.post("/bookings/<int:bid>/checkin")
@login_required
def checkin(bid):
    db = get_db()
    cur = db.cursor(dictionary=True)
    try:
        cur.execute(BOOKING_SELECT + " WHERE b.id = %s FOR UPDATE", (bid,))
        booking = cur.fetchone()
        if not booking:
            abort(404)
        if booking["status"] != "Confirmed":
            flash("Only confirmed bookings can be checked in.", "error")
            return redirect(url_for("booking_detail", bid=bid))
        if booking["check_in"] > date.today():
            flash(
                "Check-in is allowed only on or after "
                + booking["check_in"].strftime("%d %b %Y") + ".",
                "error",
            )
            return redirect(url_for("booking_detail", bid=bid))

        id_proof = request.form.get("id_proof", "").strip()[:50]
        address = request.form.get("address", "").strip()[:200]

        cur.execute("UPDATE bookings SET status = 'Checked-in' WHERE id = %s", (bid,))
        cur.execute("UPDATE rooms SET status = 'Occupied' WHERE id = %s", (booking["room_id"],))
        if id_proof or address:
            cur.execute(
                "UPDATE guests SET id_proof = COALESCE(NULLIF(%s, ''), id_proof), "
                "address = COALESCE(NULLIF(%s, ''), address) WHERE id = %s",
                (id_proof, address, booking["guest_id"]),
            )
        db.commit()
        flash(
            f"{booking['guest_name']} checked in to room {booking['room_no']}.",
            "success",
        )
    except Error as exc:
        db.rollback()
        print("Check-in error:", exc)
        flash("Check-in failed. Please try again.", "error")
    finally:
        cur.close()
        db.close()
    return redirect(url_for("booking_detail", bid=bid))


@app.post("/bookings/<int:bid>/checkout")
@login_required
def checkout(bid):
    booking = db_one(BOOKING_SELECT + " WHERE b.id = %s", (bid,))
    if not booking:
        abort(404)
    if booking["status"] != "Checked-in":
        flash("Only checked-in guests can be checked out.", "error")
        return redirect(url_for("booking_detail", bid=bid))

    try:
        extra = decimal_of(request.form.get("extra_charges", "0").strip() or "0")
    except Exception:
        extra = Decimal("0")
    if extra < 0:
        extra = Decimal("0")

    method = request.form.get("method", "Cash")
    if method not in PAY_METHODS:
        method = "Cash"

    bill = compute_bill(booking, extra=extra)
    db = get_db()
    cur = db.cursor()
    try:
        cur.execute(
            "UPDATE bookings SET status = 'Checked-out', extra_charges = %s, "
            "total_amount = %s WHERE id = %s",
            (extra, bill["total"], bid),
        )
        cur.execute(
            "INSERT INTO payments (booking_id, amount, method) VALUES (%s, %s, %s)",
            (bid, bill["total"], method),
        )
        cur.execute("UPDATE rooms SET status = 'Available' WHERE id = %s", (booking["room_id"],))
        db.commit()
        flash("Checkout complete. Bill generated successfully.", "success")
        return redirect(url_for("bill", bid=bid))
    except Error as exc:
        db.rollback()
        print("Checkout error:", exc)
        flash("Checkout failed. Please try again.", "error")
        return redirect(url_for("booking_detail", bid=bid))
    finally:
        cur.close()
        db.close()


@app.route("/bookings/<int:bid>/bill")
@login_required
def bill(bid):
    booking = db_one(BOOKING_SELECT + " WHERE b.id = %s", (bid,))
    if not booking:
        abort(404)
    if booking["status"] != "Checked-out":
        flash("The bill is available after checkout.", "error")
        return redirect(url_for("booking_detail", bid=bid))

    payments = db_all(
        "SELECT * FROM payments WHERE booking_id = %s ORDER BY id DESC", (bid,)
    )
    bill_data = compute_bill(booking)
    return render_template(
        "bill.html",
        active="bookings",
        b=booking,
        bill=bill_data,
        payments=payments,
    )


# ------------------------------------------------------------
# ROOMS
# ------------------------------------------------------------
@app.route("/rooms")
@login_required
def rooms():
    rows = db_all(
        """
        SELECT r.*,
               (SELECT COUNT(*) FROM bookings b
                WHERE b.room_id = r.id
                  AND b.status IN ('Enquiry', 'Confirmed', 'Checked-in')) AS active_bookings
        FROM rooms r
        ORDER BY r.room_no
        """
    )
    return render_template("rooms.html", active="rooms", rooms=rows)


def room_form_data():
    return dict(
        room_no=request.form.get("room_no", "").strip(),
        room_type=request.form.get("room_type", "").strip(),
        price_per_night=request.form.get("price_per_night", "").strip(),
        capacity=request.form.get("capacity", "2").strip(),
        floor=request.form.get("floor", "1").strip(),
        status=request.form.get("status", "Available").strip(),
        description=request.form.get("description", "").strip()[:255],
    )


def validate_room(data):
    errors = []
    if not data["room_no"]:
        errors.append("Room number is required.")
    if not data["room_type"]:
        errors.append("Room type is required.")
    try:
        if Decimal(data["price_per_night"]) <= 0:
            errors.append("Price per night must be greater than zero.")
    except Exception:
        errors.append("Price per night must be a number.")
    try:
        if int(data["capacity"]) < 1:
            errors.append("Capacity must be at least 1.")
    except ValueError:
        errors.append("Capacity must be a whole number.")
    try:
        if int(data["floor"]) < 0:
            errors.append("Floor cannot be negative.")
    except ValueError:
        errors.append("Floor must be a whole number.")
    if data["status"] not in ROOM_STATUSES:
        errors.append("Invalid room status.")
    return errors


@app.route("/rooms/add", methods=["GET", "POST"])
@login_required
def room_add():
    if request.method == "POST":
        data = room_form_data()
        errors = validate_room(data)
        if errors:
            for error in errors:
                flash(error, "error")
        else:
            try:
                db_run(
                    """INSERT INTO rooms
                       (room_no, room_type, price_per_night, capacity, floor, status, description)
                       VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                    (data["room_no"], data["room_type"], Decimal(data["price_per_night"]),
                     int(data["capacity"]), int(data["floor"]), data["status"],
                     data["description"]),
                )
                flash(f"Room {data['room_no']} added.", "success")
                return redirect(url_for("rooms"))
            except mysql.connector.IntegrityError:
                flash(f"Room number {data['room_no']} already exists.", "error")
            except Error as exc:
                print("Add room error:", exc)
                flash("Could not add the room.", "error")

    return render_template(
        "room_form.html", active="rooms", room=None, title="Add room",
        types=["Standard AC", "Deluxe King", "Family Suite", "Executive Room"],
        statuses=ROOM_STATUSES,
    )


@app.route("/rooms/<int:rid>/edit", methods=["GET", "POST"])
@login_required
def room_edit(rid):
    room = db_one("SELECT * FROM rooms WHERE id = %s", (rid,))
    if not room:
        abort(404)

    if request.method == "POST":
        data = room_form_data()
        errors = validate_room(data)
        if errors:
            for error in errors:
                flash(error, "error")
        else:
            try:
                db_run(
                    """UPDATE rooms
                       SET room_no = %s, room_type = %s, price_per_night = %s,
                           capacity = %s, floor = %s, status = %s, description = %s
                       WHERE id = %s""",
                    (data["room_no"], data["room_type"], Decimal(data["price_per_night"]),
                     int(data["capacity"]), int(data["floor"]), data["status"],
                     data["description"], rid),
                )
                flash(f"Room {data['room_no']} updated.", "success")
                return redirect(url_for("rooms"))
            except mysql.connector.IntegrityError:
                flash(f"Room number {data['room_no']} is already used by another room.", "error")
            except Error as exc:
                print("Edit room error:", exc)
                flash("Could not update the room.", "error")

    return render_template(
        "room_form.html", active="rooms", room=room,
        title=f"Edit room {room['room_no']}",
        types=["Standard AC", "Deluxe King", "Family Suite", "Executive Room"],
        statuses=ROOM_STATUSES,
    )


@app.post("/rooms/<int:rid>/delete")
@login_required
def room_delete(rid):
    room = db_one("SELECT * FROM rooms WHERE id = %s", (rid,))
    if not room:
        abort(404)

    used = scalar("SELECT COUNT(*) FROM bookings WHERE room_id = %s", (rid,))
    if used:
        flash(
            f"Room {room['room_no']} has {used} booking(s) in history and cannot be deleted. "
            "Set its status to Maintenance instead.",
            "error",
        )
    elif room["status"] == "Occupied":
        flash("A guest is currently in this room.", "error")
    else:
        db_run("DELETE FROM rooms WHERE id = %s", (rid,))
        flash(f"Room {room['room_no']} deleted.", "success")
    return redirect(url_for("rooms"))


# ------------------------------------------------------------
# REPORTS
# ------------------------------------------------------------
@app.route("/reports")
@login_required
def reports():
    start = parse_date(request.args.get("start"), date.today().replace(day=1))
    end = parse_date(request.args.get("end"), date.today())
    if end < start:
        start, end = end, start

    summary = db_one(
        """SELECT COUNT(*) AS bookings,
                  COALESCE(SUM(total_amount), 0) AS billed
           FROM bookings
           WHERE status = 'Checked-out' AND check_in BETWEEN %s AND %s""",
        (start, end),
    )
    revenue = db_one(
        """SELECT COALESCE(SUM(amount), 0) AS total, COUNT(*) AS payments
           FROM payments WHERE DATE(paid_at) BETWEEN %s AND %s""",
        (start, end),
    )
    by_method = db_all(
        """SELECT method, COUNT(*) AS payments, COALESCE(SUM(amount), 0) AS amount
           FROM payments WHERE DATE(paid_at) BETWEEN %s AND %s
           GROUP BY method ORDER BY amount DESC""",
        (start, end),
    )
    by_type = db_all(
        """SELECT r.room_type, COUNT(*) AS bookings,
                  COALESCE(SUM(b.total_amount), 0) AS revenue
           FROM bookings b
           JOIN rooms r ON r.id = b.room_id
           WHERE b.status = 'Checked-out' AND b.check_in BETWEEN %s AND %s
           GROUP BY r.room_type ORDER BY revenue DESC""",
        (start, end),
    )
    status_counts = {row["status"]: row["c"] for row in db_all(
        "SELECT status, COUNT(*) AS c FROM bookings GROUP BY status"
    )}
    payments = db_all(
        """SELECT p.id, p.amount, p.method, p.paid_at, g.name AS guest_name,
                  r.room_no, b.id AS booking_id
           FROM payments p
           JOIN bookings b ON b.id = p.booking_id
           JOIN guests g ON g.id = b.guest_id
           JOIN rooms r ON r.id = b.room_id
           WHERE DATE(p.paid_at) BETWEEN %s AND %s
           ORDER BY p.paid_at DESC""",
        (start, end),
    )
    total_rooms = scalar("SELECT COUNT(*) FROM rooms")
    occupied = scalar("SELECT COUNT(*) FROM rooms WHERE status = 'Occupied'")

    if request.args.get("export") == "csv":
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(["Payment ID", "Date", "Booking ID", "Guest", "Room", "Method", "Amount (INR)"])
        for row in payments:
            writer.writerow([
                row["id"], row["paid_at"].strftime("%Y-%m-%d %H:%M"),
                row["booking_id"], row["guest_name"], row["room_no"],
                row["method"], row["amount"],
            ])
        return Response(
            buffer.getvalue(),
            mimetype="text/csv",
            headers={
                "Content-Disposition":
                    f"attachment; filename=hotel-tulsi-payments-{start}-to-{end}.csv"
            },
        )

    return render_template(
        "reports.html",
        active="reports",
        start=start,
        end=end,
        summary=summary,
        revenue=revenue,
        by_method=by_method,
        by_type=by_type,
        status_counts=status_counts,
        payments=payments,
        occupancy=round(occupied / total_rooms * 100) if total_rooms else 0,
    )


# ------------------------------------------------------------
if __name__ == "__main__":
    print("Hotel Tulsi HMS running at http://127.0.0.1:5000")
    app.run(debug=True)
