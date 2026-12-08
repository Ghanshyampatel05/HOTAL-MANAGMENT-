-- ============================================================
-- HOTEL TULSI, MEHSANA - Hotel Management System
-- database/schema.sql  (Class XII Computer Science project)
--
-- Yeh file `python init_db.py` se automatic chalti hai.
-- Workbench mein manually chalana ho to poori file open karke
-- lightning bolt dabao.
-- ============================================================

CREATE DATABASE IF NOT EXISTS tulsi_hotel
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE tulsi_hotel;

-- 1. Staff / admin logins -------------------------------------
CREATE TABLE IF NOT EXISTS users (
  id            INT AUTO_INCREMENT PRIMARY KEY,
  username      VARCHAR(50)  NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  full_name     VARCHAR(100) NOT NULL,
  role          ENUM('admin','receptionist') NOT NULL DEFAULT 'receptionist',
  created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 2. Rooms ------------------------------------------------------
CREATE TABLE IF NOT EXISTS rooms (
  id              INT AUTO_INCREMENT PRIMARY KEY,
  room_no         VARCHAR(10)   NOT NULL UNIQUE,
  room_type       VARCHAR(50)   NOT NULL,
  price_per_night DECIMAL(10,2) NOT NULL,
  capacity        INT           NOT NULL DEFAULT 2,
  floor           INT           NOT NULL DEFAULT 1,
  status          ENUM('Available','Occupied','Maintenance') NOT NULL DEFAULT 'Available',
  description     VARCHAR(255)
) ENGINE=InnoDB;

-- 3. Guests -----------------------------------------------------
CREATE TABLE IF NOT EXISTS guests (
  id         INT AUTO_INCREMENT PRIMARY KEY,
  name       VARCHAR(100) NOT NULL,
  phone      VARCHAR(15)  NOT NULL,
  email      VARCHAR(100),
  address    VARCHAR(200),
  id_proof   VARCHAR(50),
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_guest_phone (phone)
) ENGINE=InnoDB;

-- 4. Bookings (Enquiry -> Confirmed -> Checked-in -> Checked-out)
CREATE TABLE IF NOT EXISTS bookings (
  id            INT AUTO_INCREMENT PRIMARY KEY,
  guest_id      INT           NOT NULL,
  room_id       INT           NOT NULL,
  check_in      DATE          NOT NULL,
  check_out     DATE          NOT NULL,
  adults        INT           NOT NULL DEFAULT 1,
  children      INT           NOT NULL DEFAULT 0,
  room_rate     DECIMAL(10,2) NOT NULL DEFAULT 0,
  extra_charges DECIMAL(10,2) NOT NULL DEFAULT 0,
  total_amount  DECIMAL(10,2) NOT NULL DEFAULT 0,
  status        ENUM('Enquiry','Confirmed','Checked-in','Checked-out','Cancelled')
                NOT NULL DEFAULT 'Enquiry',
  notes         VARCHAR(255),
  created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_booking_guest FOREIGN KEY (guest_id) REFERENCES guests(id),
  CONSTRAINT fk_booking_room  FOREIGN KEY (room_id)  REFERENCES rooms(id),
  INDEX idx_booking_status (status),
  INDEX idx_booking_dates (check_in, check_out)
) ENGINE=InnoDB;

-- 5. Payments ---------------------------------------------------
CREATE TABLE IF NOT EXISTS payments (
  id         INT AUTO_INCREMENT PRIMARY KEY,
  booking_id INT           NOT NULL,
  amount     DECIMAL(10,2) NOT NULL,
  method     ENUM('Cash','UPI','Card') NOT NULL DEFAULT 'Cash',
  paid_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_payment_booking FOREIGN KEY (booking_id)
    REFERENCES bookings(id) ON DELETE CASCADE,
  INDEX idx_payment_date (paid_at)
) ENGINE=InnoDB;
