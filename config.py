"""
config.py - Hotel Tulsi Management System
-----------------------------------------
All settings in one place. Change DB_PASSWORD below to your MySQL root password.
You can also set the same values as environment variables (useful on a school PC).
"""
import os

# ---------------- MySQL settings ----------------
DB_HOST = "localhost"
DB_USER = "root"
DB_PASSWORD = "1234"        # <-- your MySQL root password
DB_NAME = "tulsi_hotel"     # created by init_db.py

# ---------------- Flask settings ----------------
SECRET_KEY = os.environ.get(
    "HOTEL_SECRET_KEY",
    "tulsi-hotel-mehsana-class12-project-secret-2026",
)

# ---------------- Hotel details (used on the bill) ----------------
HOTEL_NAME = "Hotel Tulsi"
HOTEL_TAGLINE = "Rooms & Pure Veg Restaurant"
HOTEL_ADDRESS = "Bus Stand Highway, Nagalpur Road, Mehsana, Gujarat 384002"
HOTEL_PHONE = "+91 98765 43210"
HOTEL_EMAIL = "stay@hoteltulsi.in"
HOTEL_GSTIN = "24ABCDE1234F1Z5"
