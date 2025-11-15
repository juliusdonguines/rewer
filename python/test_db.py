from config import DB_CONFIG
import mysql.connector

try:
    db = mysql.connector.connect(**DB_CONFIG)
    print("✅ Database connection successful!")
    db.close()
except mysql.connector.Error as err:
    print("❌ Connection failed:", err)
