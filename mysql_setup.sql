-- Run as database administrator. Create a separate limited database user in MySQL.
CREATE DATABASE IF NOT EXISTS little_steps CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
-- SQLAlchemy creates center_state automatically on first start.
-- DATABASE_URL=mysql+pymysql://username:URL_encoded_password@127.0.0.1:3306/little_steps?charset=utf8mb4
