# Viva Guide — Hotel Tulsi Hotel Management System

For Class XII Computer Science practical exam.
Read this in order. Do not try to memorise code. Learn the **flow**.

---

## 0. Read this first

You do **not** need to know all 1,500 lines.
You need to explain **6 Python ideas**, **5 SQL patterns**, and **one booking story**.

If you can do those three things, you can answer almost every question.

---

## 1. Your 60-second answer (memorise this)

> "My project is **Hotel Tulsi**, a hotel management website for a hotel in Mehsana.
> It has two parts. The public part shows the rooms and a **booking form**.
> The staff part has a **login**, a **dashboard**, **booking management**,
> **check-in / check-out**, a **GST bill** and **reports**.
> I used **Python Flask** for the back end, **MySQL** for the database,
> and **HTML/CSS templates (Jinja2)** for the front end.
> I tested the full flow: a guest sends a booking, the front desk confirms it,
> checks the guest in, checks out, and the system prints a GST bill."

That answer alone is 70% of the viva.

---

## 2. The big picture

```
Guest's browser
      |
      |  HTTP request   (GET / , POST /book)
      v
Flask app  (app.py)          <-- Python code decides what to do
      |
      |  SQL queries   (SELECT, INSERT, UPDATE)
      v
MySQL database  (tulsi_hotel) <-- stores rooms, guests, bookings, payments
      |
      |  rows of data
      v
Jinja template  (landing.html, dashboard.html, ...)
      |
      |  finished HTML
      v
Browser shows the page
```

**Front end** = what the user sees (HTML, CSS, JavaScript, Jinja templates).
**Back end** = Python logic in `app.py`.
**Database** = MySQL tables.

A normal website without a database can only *show* information.
Your website can **store, change and calculate** information — that is why it is a
"management system", not just a page.

---

## 3. One booking, step by step (the story you tell the examiner)

Follow this story and point at the screen while you speak.

1. **Guest opens `/`** → Flask runs `home()` → reads rooms from MySQL → sends
   `landing.html` to the browser.
2. **Guest fills the form** and clicks *Request booking*.
   The form sends a **POST** request to `/book` with these fields:
   `name, phone, email, check_in, check_out, room_type, guests, message`.
3. **Flask `book()`** reads the values using `request.form.get(...)`.
4. **Validation** — name length, 10-digit phone, dates, check-out after check-in,
   maximum 30 nights. Bad input → red message on the form.
5. **Availability check** — one SQL query finds a room of that type that has
   **no overlapping booking** for those dates.
6. **Two INSERTs** — one guest row (or reuse an existing guest by phone),
   one booking row with status **Enquiry**.
7. **Redirect + flash** — the page reloads with
   "Booking request #7 received".
8. **Admin logs in** → `login()` checks the password hash → stores `user_id`
   in the **session** (a cookie remembers the login).
9. **Dashboard** → `COUNT()` queries show occupancy, arrivals, departures, revenue.
10. **Confirm** → `UPDATE bookings SET status='Confirmed'`.
11. **Check-in** → booking becomes `Checked-in`, room becomes `Occupied`,
    ID proof and address are saved.
12. **Check-out** → Python calculates the bill, inserts a payment row,
    booking becomes `Checked-out`, room becomes `Available`.
13. **Bill page** → shows nights × rate + extra + GST and a **PAID** stamp.

If the examiner asks "show me how the data travels", this is the answer.

---

## 4. The only 6 Python/Flask ideas you need

### Idea 1 — A route = a URL mapped to a function

```python
@app.route("/book", methods=["POST"])
def book():
    ...
```

Read it as: *"When the browser sends POST to /book, run the function `book()`."*

- `GET` = asking for a page (typing a URL, clicking a link).
- `POST` = sending data (submitting a form).

### Idea 2 — `render_template` fills an HTML file

```python
return render_template("dashboard.html", stats=stats, recent=recent)
```

Python sends variables to the HTML file. The HTML file uses them with `{{ }}`.

### Idea 3 — `request.form` gives the form values

```python
name = request.form.get("name", "").strip()
```

- `request.form` = everything the form posted.
- `.get("name", "")` = get field `name`; empty string if missing.
- `.strip()` = remove extra spaces.

### Idea 4 — A database cursor runs SQL

```python
cur.execute("SELECT * FROM rooms WHERE room_type = %s", (room_type,))
room = cur.fetchone()
```

- `execute` = run the query.
- `fetchone()` = one row, `fetchall()` = all rows.
- `db.commit()` = permanently save an INSERT/UPDATE/DELETE.
- `%s` = safe placeholder (not string joining) → blocks SQL injection.

### Idea 5 — `session` remembers who is logged in

```python
session["user_id"] = user["id"]
```

The session is stored in a signed cookie in the browser. On every staff page,
`login_required` checks `session.get("user_id")`. If it is missing → redirect to login.

### Idea 6 — Jinja turns data into HTML

```html
{% for b in bookings %}
  <tr><td>{{ b.guest_name }}</td><td>{{ b.status }}</td></tr>
{% endfor %}
```

- `{% %}` = logic (for, if).
- `{{ }}` = print a value.
- Auto-escaping: user text is escaped, so `<script>` cannot run (XSS protection).

That is genuinely all the Python you must defend.

---

## 5. The 5 SQL patterns you need

### 1. SELECT with JOIN (booking + guest + room)

```sql
SELECT b.*, g.name AS guest_name, r.room_no
FROM bookings b
JOIN guests g ON g.id = b.guest_id
JOIN rooms  r ON r.id = b.room_id
```

A booking stores only IDs (`guest_id`, `room_id`). JOIN fetches the real names.

### 2. INSERT

```sql
INSERT INTO bookings (guest_id, room_id, check_in, check_out, status)
VALUES (%s, %s, %s, %s, 'Enquiry')
```

### 3. UPDATE

```sql
UPDATE rooms SET status = 'Occupied' WHERE id = %s
```

### 4. COUNT / SUM (dashboard and reports)

```sql
SELECT COUNT(*) FROM rooms WHERE status = 'Occupied';
SELECT COALESCE(SUM(amount), 0) FROM payments WHERE MONTH(paid_at) = MONTH(CURDATE());
```

### 5. NOT EXISTS — the availability check

```sql
SELECT r.id FROM rooms r
WHERE r.room_type = %s
  AND NOT EXISTS (
      SELECT 1 FROM bookings b
      WHERE b.room_id = r.id
        AND b.status IN ('Enquiry','Confirmed','Checked-in')
        AND b.check_in  < %s     -- requested check-out
        AND b.check_out > %s     -- requested check-in
  )
```

Meaning: *"give me a room of this type where no active booking overlaps my dates."*
The overlap rule is the important line:

```
existing.check_in < new.check_out
AND existing.check_out > new.check_in
```

---

## 6. Which file does what

| File | Job |
|---|---|
| `app.py` | All routes: pages, booking, login, dashboard, rooms, checkout, bill, reports |
| `config.py` | MySQL password, secret key, hotel name/address for the bill |
| `init_db.py` | Creates the database, tables, admin user, 18 rooms and demo data |
| `database/schema.sql` | Table definitions (copy this into your report) |
| `templates/landing.html` | Public website + booking form |
| `templates/login.html` | Staff login page |
| `templates/admin_base.html` | Sidebar + top bar shared by every staff page |
| `templates/dashboard.html` | Occupancy, arrivals, departures, revenue |
| `templates/bookings.html` | Booking list, filters, search |
| `templates/booking_detail.html` | One booking: confirm, check-in, checkout form |
| `templates/rooms.html` | Room list |
| `templates/room_form.html` | Add / edit room |
| `templates/bill.html` | Printable GST invoice |
| `templates/reports.html` | Revenue and payment reports |
| `static/css/admin.css` | Staff panel design |
| `run.bat` | Double-click to start the server |

---

## 7. Your 6-minute demo script

1. **Home page** — "This is the public website. Rooms, menu and photos."
2. **Scroll to booking form** — submit a booking for a future date.
   Say: *"It checks availability in MySQL before saving."*
3. **Login** — `admin / admin123`. Say: *"The password is checked against a hash."*
4. **Dashboard** — point at occupancy ring, pending enquiry, revenue.
5. **Open the new booking** — *"Status is Enquiry. I confirm it."*
6. **Check-in** — enter ID proof → *"Room becomes Occupied automatically."*
7. **Checkout** — add ₹250 extra → *"GST 12% is added, payment row inserted, room becomes Available."*
8. **Bill** — *"This is the printable tax invoice."*
9. **Rooms** — add a room / change a price. *"CRUD: Create, Read, Update, Delete."*
10. **Reports** — date range, revenue by UPI/Cash/Card, export CSV.

Rehearse this twice. Confidence comes from repetition, not reading.

---

## 8. 20 viva questions with simple answers

**1. What is your project?**
A hotel management website with a public booking form and a staff panel for bookings,
rooms, check-in/out, billing and reports.

**2. Why did you use Flask?**
Flask is a small Python web framework. It maps URLs to Python functions and renders
HTML templates. It connects easily to MySQL.

**3. What is a route?**
A URL mapped to a Python function, written with `@app.route`.

**4. What is front end and back end?**
Front end = what the user sees (HTML/CSS/JS). Back end = Python logic and database.

**5. Why MySQL instead of storing data in a file?**
A database can search, filter, join tables and handle many records safely.
A text file cannot do joins or enforce relationships.

**6. Explain your tables.**
`users` (staff login), `rooms` (room no, type, price, status), `guests` (name, phone,
ID proof), `bookings` (guest_id, room_id, dates, status, amount), `payments`
(booking_id, amount, method).

**7. What is a primary key?**
A column that uniquely identifies each row. Example: `rooms.id`.

**8. What is a foreign key?**
A column that points to a primary key in another table. Example:
`bookings.room_id → rooms.id`. It keeps data consistent.

**9. What is CRUD?**
Create, Read, Update, Delete. Rooms module does all four.

**10. Difference between GET and POST?**
GET asks for a page and puts data in the URL. POST sends data in the request body,
used for forms and logins.

**11. What happens when a guest submits the booking form?**
POST to `/book` → `request.form` → validation → availability SQL →
INSERT guest + booking → redirect with success message.

**12. How do you check room availability?**
No active booking may overlap the dates:
`existing.check_in < new.check_out AND existing.check_out > new.check_in`.

**13. How does login work?**
`login()` reads username, fetches the user, compares the password with
`check_password_hash()`, then stores `user_id` in the session.

**14. Why hash passwords?**
So the database never stores the real password. Even if someone reads the table,
they cannot log in with it.

**15. What is a session?**
A small signed cookie that remembers the logged-in user between requests.

**16. How do you stop SQL injection?**
All queries use `%s` placeholders and pass values separately. The database treats
them as data, never as SQL commands.

**17. How is the bill calculated?**
`nights = check_out - check_in`; room charge = nights × rate; add extras;
add GST 12% (18% if tariff > ₹7,500); total is stored and a payment row is inserted.

**18. What are your booking statuses?**
Enquiry → Confirmed → Checked-in → Checked-out; or Cancelled.

**19. What is occupancy percentage?**
`(occupied rooms ÷ total rooms) × 100`, shown as the ring on the dashboard.

**20. What was the biggest error you faced?**
The MySQL password was written in the wrong place in `config.py`
(`os.environ.get("1234","")` read an environment variable instead of using the
password). The connection failed with error 1045. I fixed it by setting
`DB_PASSWORD = "1234"` and re-ran `init_db.py`.

*(This is a true, specific answer — examiners love it.)*

---

## 9. "Explain this code" — four snippets decoded

### Snippet A

```python
@app.route("/book", methods=["POST"])
def book():
    name = request.form.get("name", "").strip()
```

> "This creates the `/book` route for form submissions. The function reads the
> `name` field from the posted form, uses an empty string if it is missing,
> and removes extra spaces."

### Snippet B

```python
booking_id = db_run(
    """INSERT INTO bookings (guest_id, room_id, check_in, check_out, status)
       VALUES (%s, %s, %s, %s, 'Enquiry')""",
    (guest_id, room["id"], check_in, check_out),
)
```

> "This inserts a new booking row with status Enquiry. The `%s` placeholders are
> filled safely by the connector, and `db_run` commits the transaction."

### Snippet C

```html
{% for b in recent %}
  <tr>
    <td>{{ b.guest_name }}</td>
    <td><span class="badge badge-{{ b.status|lower }}">{{ b.status }}</span></td>
  </tr>
{% endfor %}
```

> "Jinja loops over the bookings sent from Python. Each row prints the guest name
> and a status badge whose CSS class is built from the status."

### Snippet D

```python
@login_required
def dashboard():
    ...
```

> "The decorator checks `session['user_id']`. If the user is not logged in,
> it redirects to the login page. This protects every staff page."

---

## 10. The AI question — read this carefully

You asked how to tell the jury this was not made by AI.
I will not help you lie, because one follow-up question can expose it and that is
much worse than the truth.

But here is the practical reality:

- **Understanding is the real proof.** After this guide and the practice tasks,
  you can explain and modify the project. That makes it yours in the way that matters.
- **If your school allows AI as a helper**, the safe answer is:
  *"I used AI as a learning assistant for some parts, and I tested and modified
  every module. I can explain any route or table."*
  Many schools accept this.
- **If you are asked directly and your school forbids AI**, do not invent a story.
  Say you took help and that you understand the code. Then prove it by making a
  small change live.
- **Do not memorise a fake story.** Examiners ask "what did you write first?" and
  "why this line?" — a made-up story breaks immediately.

The honest sentence that works:

> "I built this project with guidance, and I can explain and change every part of it.
> Ask me any module."

Then open the code and answer. That is stronger than any claim.

---

## 11. Prove it is yours — 5 small changes you can make live

Practise these. If the examiner says "change something", you must not freeze.

1. **Change the hotel name** → `config.py` → `HOTEL_NAME = "Hotel Highness"`.
   Restart → the bill header changes.
2. **Change a room price** → Rooms → Edit → save. The booking form shows the new price.
3. **Add a room** → Rooms → + Add room → room 401.
4. **Change GST** → `app.py` → `GST_SMALL = Decimal("0.12")` → change to `0.18`.
   Check out a booking and watch the bill change.
5. **Change a booking status** → Bookings → open → Confirm / Cancel.

If you can do these five without help, you are ready.

---

## 12. Five-day study plan (before viva)

| Day | What to do | Time |
|---|---|---|
| 1 | Run the project. Do the 6-minute demo twice. Read section 1–3. | 45 min |
| 2 | Read section 4 and 5. Open `app.py` and find each of the 6 ideas. | 45 min |
| 3 | Read the 20 Q&A. Cover the answers and say them aloud. | 45 min |
| 4 | Do the 5 practice changes. Break something, fix it. | 1 hr |
| 5 | Full mock viva with a friend/parent. Explain without looking. | 45 min |

Do not read the whole `app.py` line by line. Follow the six ideas.

---

## 13. Glossary (say these correctly)

| Word | Meaning |
|---|---|
| Flask | Python web framework |
| Route | URL → function |
| Template | HTML file that Jinja fills with data |
| Jinja2 | Template engine (`{% %}`, `{{ }}`) |
| Session | Login memory stored in a cookie |
| Hash | One-way scrambled password |
| CRUD | Create, Read, Update, Delete |
| Primary key | Unique row ID |
| Foreign key | Link to another table's ID |
| JOIN | Combine rows from two tables |
| Parameterised query | `%s` placeholders that stop SQL injection |
| GET / POST | Read a page / submit data |
| GST | Tax added to the bill (12% or 18%) |
| Occupancy | Percentage of rooms currently occupied |
| CSV | Comma-separated file for reports |

---

## 14. If you get stuck in the viva

Say this, then look:

> "Let me trace the flow: the form posts to this route, the route runs this query,
> and the template shows the result."

Then open the file. Tracing is a skill; examiners respect it more than memory.

Good luck. You built something real — now learn to explain it.
