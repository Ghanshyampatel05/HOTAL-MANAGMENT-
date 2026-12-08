# Hotel Tulsi, Mehsana — Hotel Management System

Class XII Computer Science project · Python + Flask + MySQL

A complete hotel management website: a public hotel page with a booking form, a staff
login, a live dashboard, room management, check-in / check-out, GST billing and reports.

---

## 1. What the project does

**Public website (`/`)**
- Hotel landing page with rooms, dining menu and photo gallery
- Online booking enquiry form (name, phone, dates, room type, guests)
- The system checks real availability for the selected dates before accepting the request

**Staff panel (`/login`)**
- Secure login (password is stored as a hash, never as plain text)
- **Dashboard** — occupancy, pending enquiries, arrivals, departures, monthly revenue
- **Bookings** — search, filter by status, open a booking
- **Booking lifecycle** — Enquiry → Confirmed → Checked-in → Checked-out (or Cancelled)
- **Check-in** — ID proof and address capture, room becomes Occupied
- **Check-out** — extra charges, payment method, automatic GST bill, room becomes Available
- **Rooms** — add / edit / delete rooms, tariffs, capacity and housekeeping status
- **Reports** — date-range revenue, payment methods, room-type performance, CSV export

**Billing**
- Room charge = nights × tariff
- Extra charges (restaurant, laundry, late checkout)
- GST 12% (18% if tariff above ₹7,500)
- Printable tax invoice

---

## 2. Technology used

| Layer | Technology |
|---|---|
| Front end | HTML5, CSS3, JavaScript, Jinja2 templates |
| Back end | Python 3.14, Flask 3.1 |
| Database | MySQL 8 (mysql-connector-python) |
| Security | Werkzeug password hashing, parameterised SQL queries, Flask sessions |

---

## 3. Folder structure

```
hotel(BY DEEPSEEK)/
├── app.py                  # All Flask routes (public site + staff panel)
├── config.py               # MySQL password, secret key, hotel details
├── init_db.py              # Creates database, tables, admin and demo data
├── requirements.txt
├── run.bat                 # Double-click to start on Windows
├── README.md
├── database/
│   └── schema.sql          # Table definitions (for the report)
├── static/
│   └── css/admin.css       # Staff panel styling
└── templates/
    ├── landing.html        # Public hotel website + booking form
    ├── login.html          # Staff login
    ├── admin_base.html     # Shared staff layout
    ├── dashboard.html
    ├── bookings.html
    ├── booking_detail.html
    ├── rooms.html
    ├── room_form.html
    ├── bill.html
    └── reports.html
```

---

## 4. Setup (first time only)

### Step 1 — Install the Python packages

```bat
pip install -r requirements.txt
```

(Flask and mysql-connector-python are already installed on this PC.)

### Step 2 — Put your MySQL password in `config.py`

Open `config.py` and change:

```python
DB_PASSWORD = ""      # <-- your MySQL root password
```

### Step 3 — Create the database

```bat
python init_db.py
```

This creates the `tulsi_hotel` database, all tables, the admin login and demo data
(18 rooms, 6 guests, 6 bookings). To rebuild from scratch later:

```bat
python init_db.py --reset
```

### Step 4 — Run the website

```bat
python app.py
```

Open **http://127.0.0.1:5000** in the browser.

Staff login: **admin / admin123** → http://127.0.0.1:5000/login

---

## 5. Demo script (for the viva)

1. Open the public website and scroll to **Reserve your stay**.
2. Submit a booking for tomorrow → the success message shows a booking number.
3. Sign in as `admin / admin123`.
4. Dashboard shows the new **pending enquiry**.
5. Open **Bookings** → open the new booking → **Confirm booking**.
6. **Check in** the guest (enter ID proof) → room status changes to *Occupied*.
7. Go to the booking → add extra charges (e.g. ₹250 restaurant) → **Complete checkout**.
8. The **GST bill** opens → click **Print bill**.
9. **Rooms** → add a room or edit a tariff.
10. **Reports** → choose a date range → show revenue by method / room type → **Export CSV**.

---

## 6. Database design

```
users      (id, username, password_hash, full_name, role, created_at)
rooms      (id, room_no, room_type, price_per_night, capacity, floor, status, description)
guests     (id, name, phone, email, address, id_proof, created_at)
bookings   (id, guest_id, room_id, check_in, check_out, adults, room_rate,
            extra_charges, total_amount, status, notes, created_at)
payments   (id, booking_id, amount, method, paid_at)
```

Relationships:

```mermaid
erDiagram
    GUESTS ||--o{ BOOKINGS : "makes"
    ROOMS  ||--o{ BOOKINGS : "is assigned to"
    BOOKINGS ||--o{ PAYMENTS : "is paid by"
```

- `bookings.guest_id` → `guests.id`
- `bookings.room_id` → `rooms.id`
- `payments.booking_id` → `bookings.id`

**Why `room_rate` is stored in `bookings`:** if the tariff changes later, old bills still
show the price the guest actually agreed to.

**Availability rule:** a room is free for a date range when no active booking
(`Enquiry`, `Confirmed`, `Checked-in`) overlaps it:

```sql
b.check_in < requested_check_out AND b.check_out > requested_check_in
```

---

## 7. Security notes (good viva points)

- Passwords are stored with `werkzeug.security.generate_password_hash` — the database
  never contains the plain password.
- Every SQL query uses `%s` placeholders, so SQL injection is blocked.
- Jinja2 auto-escapes all user input, which blocks script injection (XSS).
- Staff pages are protected by a `login_required` session check.

Limitations to mention honestly: no CSRF token, no HTTPS (local project), default demo
password should be changed before real use.

---

## 8. Troubleshooting

| Problem | Fix |
|---|---|
| `Access denied for user 'root'@'localhost'` | Wrong `DB_PASSWORD` in `config.py` |
| `Unknown database 'tulsi_hotel'` | Run `python init_db.py` |
| `ModuleNotFoundError: mysql` | Run `pip install mysql-connector-python` |
| Port 5000 already in use | Close the other `python app.py` window, or change the port in `app.py` |
| Photos / fonts do not load in the demo | The landing page uses Google Fonts and Unsplash images; connect to the internet once, or replace the image URLs with local files |

---

## 9. Project report checklist

- [ ] Synopsis / introduction
- [ ] System requirement (Python, MySQL, browser)
- [ ] DFD Level 0 and Level 1
- [ ] ER diagram (above)
- [ ] Table structures with data types (from `schema.sql`)
- [ ] Source code listing (`app.py`, `init_db.py`, templates)
- [ ] Output screenshots (home, booking form, login, dashboard, rooms, check-in, bill, reports)
- [ ] Conclusion and future scope
- [ ] Bibliography (Flask docs, MySQL docs, NCERT Computer Science)
