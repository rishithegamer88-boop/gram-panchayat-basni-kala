import os
import sqlite3
from werkzeug.security import generate_password_hash

# 1. डेटाबेस फोल्डर और फाइल का सही पाथ
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(CURRENT_DIR, 'basnikala.db')

# अगर फोल्डर मौजूद न हो तो बना दे
os.makedirs(CURRENT_DIR, exist_ok=True)

def init_database():
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        # 1. Complaints Table (शिकायतों के लिए)
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS complaints (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            complaint_number TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            mobile TEXT NOT NULL,
            ward TEXT NOT NULL,
            category TEXT NOT NULL,
            description TEXT NOT NULL,
            photo TEXT,
            status TEXT DEFAULT 'लंबित',
            admin_action TEXT,
            resolution_photo TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            resolved_at TIMESTAMP
        )
        ''')

        # 2. Admins Table (एडमिन लॉगिन)
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS admins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        ''')

        # 3. Notices Table (सूचना बोर्ड)
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS notices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            notice_date TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        ''')

        # अपना पसंदीदा Admin Username और Password यहाँ डालें:
        my_username = 'admin'
        my_password = generate_password_hash('admin123')

        # एडमिन जोड़ें (अगर पहले से न हो)
        cursor.execute('SELECT * FROM admins WHERE username = ?', (my_username,))
        if not cursor.fetchone():
            cursor.execute(
                'INSERT INTO admins (username, password_hash) VALUES (?, ?)',
                (my_username, my_password)
            )
            print(f"✅ Admin यूजर '{my_username}' सफलतापूर्वक बन गया!")

        # 1 टेस्ट नोटिस जोड़ें
        cursor.execute('SELECT COUNT(*) FROM notices')
        if cursor.fetchone()[0] == 0:
            cursor.execute(
                'INSERT INTO notices (title, description, notice_date) VALUES (?, ?, ?)',
                ('ग्राम सभा की आगामी बैठक', 'सभी ग्रामवासियों को सूचित किया जाता है कि आगामी बैठक पंचायत भवन में होगी।', '2026-08-20')
            )
            print("✅ पहली नमूना सूचना (Sample Notice) जुड़ गई है।")

        conn.commit()
        conn.close()
        print("🎉 डेटाबेस और सभी टेबल्स सफलतापूर्वक तैयार हो गए हैं!")

    except Exception as e:
        print(f"❌ Error आया: {e}")

if __name__ == '__main__':
    init_database()