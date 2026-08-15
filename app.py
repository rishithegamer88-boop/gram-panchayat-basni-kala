import datetime
import os
import sqlite3
from functools import wraps
import requests
from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.security import check_password_hash
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['SECRET_KEY'] = 'basni-kala-secret-key-2026'
# एडमिन का लॉगिन सेशन ठीक 24 घंटे तक चालू रहेगा
app.config['PERMANENT_SESSION_LIFETIME'] = datetime.timedelta(hours=24)

# पाथ सेटिंग्स
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# डेटाबेस फ़ाइल को सीधे बेस डायरेक्टरी में रखें
DB_PATH = os.path.join(BASE_DIR, 'basnikala.db')

UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024  # 5 MB limit
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# -------------------------------------------------------------
# SMS Gateway Settings
# Fast2SMS पर अकाउंट बनाकर अपनी API Key यहाँ डालें (वैकल्पिक)
# -------------------------------------------------------------
FAST2SMS_API_KEY = "YOUR_FAST2SMS_API_KEY_HERE"


def send_complaint_sms(mobile, complaint_number, name):
    """नागरिक के मोबाइल नंबर पर शिकायत संख्या का SMS भेजना"""
    message = (
        f"नमस्ते {name}, ग्राम पंचायत बासनी कला में आपकी शिकायत दर्ज हो गई है। "
        f"आपकी शिकायत संख्या: {complaint_number} है। धन्यवाद।"
    )

    # यदि अभी API Key नहीं डाली है, तो टर्मिनल में प्रिंट होगा (टेस्ट मोड)
    if FAST2SMS_API_KEY == "YOUR_FAST2SMS_API_KEY_HERE":
        print(f"\n[SMS SIMULATION] 📱 To: {mobile} | Message: {message}\n")
        return True

    # असली SMS भेजने का लॉजिक
    url = "https://www.fast2sms.com/dev/bulkV2"
    payload = {
        "authorization": FAST2SMS_API_KEY,
        "message": message,
        "language": "hindi",
        "route": "q",
        "numbers": mobile,
    }
    headers = {'cache-control': "no-cache"}

    try:
        response = requests.request("POST", url, data=payload, headers=headers, timeout=5)
        return response.status_code == 200
    except Exception as e:
        print(f"SMS भेजने में समस्या आई: {e}")
        return False


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


# एडमिन लॉगिन सुरक्षा डेकोरेटर
def admin_login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'admin_logged_in' not in session:
            flash("कृपया पहले लॉगिन करें!", "error")
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)

    return decorated_function


# 1. मुख्य होम पेज
@app.route('/')
def home():
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM complaints")
    total_complaints = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM complaints WHERE status = 'लंबित'")
    pending_complaints = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM complaints WHERE status = 'कार्यवाही में'")
    in_progress_complaints = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM complaints WHERE status = 'हल हो गई'")
    resolved_complaints = cursor.fetchone()[0]

    stats = {
        'total': total_complaints,
        'pending': pending_complaints,
        'in_progress': in_progress_complaints,
        'resolved': resolved_complaints
    }

    cursor.execute("SELECT * FROM notices ORDER BY id DESC LIMIT 3")
    notices = cursor.fetchall()

    conn.close()
    return render_template('index.html', stats=stats, notices=notices)


# 2. समस्या दर्ज करने का पेज
@app.route('/complaint', methods=['GET', 'POST'])
def complaint():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        mobile = request.form.get('mobile', '').strip()
        ward = request.form.get('ward', '').strip()
        category = request.form.get('category', '').strip()
        description = request.form.get('description', '').strip()

        if not name or not mobile or not ward or not category or not description:
            flash("कृपया सभी आवश्यक फ़ील्ड भरें!", "error")
            return redirect(url_for('complaint'))

        if len(mobile) != 10 or not mobile.isdigit():
            flash("कृपया 10 अंकों का मान्य मोबाइल नंबर दर्ज करें!", "error")
            return redirect(url_for('complaint'))

        photo_filename = None
        if 'photo' in request.files:
            file = request.files['photo']
            if file and file.filename != '' and allowed_file(file.filename):
                ext = file.filename.rsplit('.', 1)[1].lower()
                unique_name = f"comp_{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}_{os.urandom(4).hex()}.{ext}"
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], unique_name))
                photo_filename = unique_name

        try:
            conn = get_db_connection()
            cursor = conn.cursor()

            cursor.execute("SELECT COUNT(*) FROM complaints")
            count = cursor.fetchone()[0] + 1
            current_year = datetime.datetime.now().year
            complaint_number = f"BK-{current_year}-{count:05d}"

            cursor.execute('''
                           INSERT INTO complaints (complaint_number, name, mobile, ward, category, description, photo,
                                                   status)
                           VALUES (?, ?, ?, ?, ?, ?, ?, 'लंबित')
                           ''', (complaint_number, name, mobile, ward, category, description, photo_filename))

            conn.commit()
            conn.close()

            # मोबाइल पर SMS भेजना
            send_complaint_sms(mobile, complaint_number, name)

            success_msg = f"""
            🎉 <strong>आपकी समस्या सफलतापूर्वक दर्ज हो गई है!</strong><br>
            शिकायत संख्या: <strong style="font-size:18px; color:#1976d2;">{complaint_number}</strong><br>
            <small>आपके मोबाइल नंबर <strong>{mobile}</strong> पर शिकायत संख्या भेज दी गई है।</small>
            """
            flash(success_msg, "success")
            return redirect(url_for('complaint'))

        except Exception as e:
            flash(f"डेटाबेस में समस्या आई: {str(e)}", "error")
            return redirect(url_for('complaint'))

    return render_template('complaint.html')


# 3. शिकायत की स्थिति देखना (Complaint Status Search)
@app.route('/complaint-status')
def complaint_status():
    complaint_num = request.args.get('complaint_number', '').strip()
    complaint_data = None
    searched = False

    if complaint_num:
        searched = True
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM complaints WHERE complaint_number = ?", (complaint_num,))
        complaint_data = cursor.fetchone()
        conn.close()

    return render_template('complaint_status.html', complaint=complaint_data, searched=searched,
                           searched_number=complaint_num)


# 4. गांव की सार्वजनिक समस्याएं (Public Complaints)
@app.route('/complaints')
def complaints():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT complaint_number, ward, category, description, status, created_at FROM complaints ORDER BY id DESC")
    all_complaints = cursor.fetchall()
    conn.close()
    return render_template('complaints.html', complaints=all_complaints)


# 5. हल हुई समस्याएं (Resolved Complaints)
@app.route('/resolved')
def resolved():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT complaint_number, ward, category, description, admin_action, resolution_photo, resolved_at FROM complaints WHERE status = 'हल हो गई' ORDER BY id DESC")
    resolved_list = cursor.fetchall()
    conn.close()
    return render_template('resolved.html', resolved_list=resolved_list)


# 6. पंचायत की सूचनाएं (Notices)
@app.route('/notices')
def notices():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM notices ORDER BY id DESC")
    all_notices = cursor.fetchall()
    conn.close()
    return render_template('notices.html', notices=all_notices)


# 7. संपर्क पेज (Contact)
@app.route('/contact')
def contact():
    return render_template('contact.html')


# --- ADMIN PANEL ROUTES ---

# 8. एडमिन लॉगिन
@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM admins WHERE username = ?", (username,))
        admin = cursor.fetchone()
        conn.close()

        if admin and check_password_hash(admin['password_hash'], password):
            session.permanent = True  # <-- यह 24 घंटे का टाइमर एक्टिव करता है
            session['admin_logged_in'] = True
            session['admin_user'] = username
            flash("सफलतापूर्वक लॉगिन हो गया!", "success")
            return redirect(url_for('admin_dashboard'))
        else:
            flash("गलत यूजरनेम या पासवर्ड!", "error")
            return redirect(url_for('admin_login'))

    return render_template('admin/login.html')


# 9. एडमिन डैशबोर्ड
@app.route('/admin/dashboard')
@admin_login_required
def admin_dashboard():
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM complaints")
    total = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM complaints WHERE status = 'लंबित'")
    pending = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM complaints WHERE status = 'कार्यवाही में'")
    in_progress = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM complaints WHERE status = 'हल हो गई'")
    resolved_count = cursor.fetchone()[0]

    stats = {'total': total, 'pending': pending, 'in_progress': in_progress, 'resolved': resolved_count}

    cursor.execute("SELECT * FROM complaints ORDER BY id DESC")
    all_complaints = cursor.fetchall()

    cursor.execute("SELECT * FROM notices ORDER BY id DESC")
    all_notices = cursor.fetchall()

    conn.close()

    return render_template('admin/dashboard.html', stats=stats, complaints=all_complaints, notices=all_notices)


# 10. एडमिन द्वारा नई सूचना जारी करना
@app.route('/admin/add-notice', methods=['POST'])
@admin_login_required
def admin_add_notice():
    title = request.form.get('title', '').strip()
    notice_date = request.form.get('notice_date', '').strip()
    description = request.form.get('description', '').strip()

    if title and notice_date and description:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO notices (title, description, notice_date) VALUES (?, ?, ?)",
                       (title, description, notice_date))
        conn.commit()
        conn.close()
        flash("नई सूचना सफलतापूर्वक प्रकाशित हो गई!", "success")

    return redirect(url_for('admin_dashboard'))


# 11. एडमिन द्वारा शिकायत देखना और स्टेटस बदलना
@app.route('/admin/complaint/<int:complaint_id>', methods=['GET', 'POST'])
@admin_login_required
def admin_complaint_detail(complaint_id):
    conn = get_db_connection()
    cursor = conn.cursor()

    if request.method == 'POST':
        status = request.form.get('status')
        admin_action = request.form.get('admin_action', '').strip()

        resolution_photo = None
        if 'resolution_photo' in request.files:
            file = request.files['resolution_photo']
            if file and file.filename != '' and allowed_file(file.filename):
                ext = file.filename.rsplit('.', 1)[1].lower()
                unique_name = f"res_{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}_{os.urandom(4).hex()}.{ext}"
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], unique_name))
                resolution_photo = unique_name

        now = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        resolved_at = now if status == 'हल हो गई' else None

        if resolution_photo:
            cursor.execute('''
                           UPDATE complaints
                           SET status           = ?,
                               admin_action     = ?,
                               resolution_photo = ?,
                               updated_at       = ?,
                               resolved_at      = ?
                           WHERE id = ?
                           ''', (status, admin_action, resolution_photo, now, resolved_at, complaint_id))
        else:
            cursor.execute('''
                           UPDATE complaints
                           SET status       = ?,
                               admin_action = ?,
                               updated_at   = ?,
                               resolved_at  = ?
                           WHERE id = ?
                           ''', (status, admin_action, now, resolved_at, complaint_id))

        conn.commit()
        flash("शिकायत की स्थिति सफलतापूर्वक अपडेट हो गई!", "success")
        conn.close()
        return redirect(url_for('admin_complaint_detail', complaint_id=complaint_id))

    cursor.execute("SELECT * FROM complaints WHERE id = ?", (complaint_id,))
    comp = cursor.fetchone()
    conn.close()

    if not comp:
        flash("शिकायत नहीं मिली!", "error")
        return redirect(url_for('admin_dashboard'))

    return render_template('admin/complaint_detail.html', complaint=comp)

# सूचना हटाने का रूट
@app.route('/admin/delete-notice/<int:notice_id>', methods=['POST'])
@admin_login_required
def admin_delete_notice(notice_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM notices WHERE id = ?", (notice_id,))
    conn.commit()
    conn.close()
    flash("सूचना सफलतापूर्वक हटा दी गई!", "success")
    return redirect(url_for('admin_dashboard'))

# शिकायत तुरंत हल करने का रूट
@app.route('/admin/resolve-complaint/<int:complaint_id>', methods=['POST'])
@admin_login_required
def admin_quick_resolve(complaint_id):
    now = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE complaints 
        SET status = 'हल हो गई', updated_at = ?, resolved_at = ? 
        WHERE id = ?
    ''', (now, now, complaint_id))
    conn.commit()
    conn.close()
    flash("शिकायत सफलतापूर्वक हल हो गई!", "success")
    return redirect(url_for('admin_dashboard'))

# शिकायत हटाने का रूट
@app.route('/admin/delete-complaint/<int:complaint_id>', methods=['POST'])
@admin_login_required
def admin_delete_complaint(complaint_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM complaints WHERE id = ?", (complaint_id,))
    conn.commit()
    conn.close()
    flash("शिकायत सफलतापूर्वक हटा दी गई!", "success")
    return redirect(url_for('admin_dashboard'))

# 12. एडमिन लॉगआउट
@app.route('/admin/logout')
def admin_logout():
    session.clear()
    flash("आप सफलतापूर्वक लॉगआउट हो चुके हैं।", "success")
    return redirect(url_for('admin_login'))


if __name__ == '__main__':
    app.run(debug=True, port=5000)