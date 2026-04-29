import sqlite3

conn = sqlite3.connect('parking_management.db')
try:
    conn.execute("ALTER TABLE vehicles ADD COLUMN owner_cnic VARCHAR(16)")
    conn.commit()
    print("Column 'owner_cnic' added successfully.")
except Exception as e:
    print(f"Note: {e}")
finally:
    conn.close()
