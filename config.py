"""
config.py - Hotel Tulsi Management System
-----------------------------------------
All settings in one place. Change DB_PASSWORD below to your MySQL root password.
You can also set the same values as environment variables (useful on a school PC).
"""
import os


DB_HOST = os.environ.get("DB_HOST", "mysql-06-ghanshyamspatel1411-ec24.c.aivencloud.com")
DB_PORT = int(os.environ.get("DB_PORT", 28634))
DB_USER = os.environ.get("DB_USER", "avnadmin")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "AVNS_ptxsSdgrf359UCVW6tm")
DB_NAME = os.environ.get("DB_NAME", "defaultdb")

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
