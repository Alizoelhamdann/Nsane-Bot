import sqlite3

def setup_db():
    conn = sqlite3.connect('vouch_system.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS vouches 
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                  receiver_id TEXT, 
                  sender_id TEXT, 
                  nominal REAL, 
                  testimoni TEXT)''')
    try:
        c.execute("ALTER TABLE vouches ADD COLUMN image_url TEXT")
        print("Database migrated: Kolom image_url aman.")
    except sqlite3.OperationalError:
        pass
    conn.commit()
    conn.close()