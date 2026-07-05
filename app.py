import os
import string
import random
import sqlite3
from flask import Flask, request, render_template, send_from_directory, abort, redirect, url_for, session

app = Flask(__name__)
app.secret_key = 'ganti-kata-rahasia-ini-sesuka-kamu'

UPLOAD_FOLDER = 'uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

ADMIN_PASSWORD = 'MHI020506'

def init_db():
    conn = sqlite3.connect('files.db')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS files (
            code TEXT PRIMARY KEY,
            filename TEXT NOT NULL,
            original_name TEXT NOT NULL,
            filesize INTEGER NOT NULL
        )
    ''')
    conn.commit()
    conn.close()

def generate_code(length=6):
    chars = string.ascii_lowercase + string.digits
    return ''.join(random.choice(chars) for _ in range(length))

def format_size(bytes_size):
    for unit in ['B', 'KB', 'MB', 'GB']:
        if bytes_size < 1024:
            return f"{bytes_size:.0f} {unit}" if unit == 'B' else f"{bytes_size:.1f} {unit}"
        bytes_size /= 1024
    return f"{bytes_size:.1f} TB"

def get_all_files():
    conn = sqlite3.connect('files.db')
    rows = conn.execute('SELECT code, original_name, filesize FROM files ORDER BY rowid DESC').fetchall()
    conn.close()
    return rows

@app.route('/', methods=['GET'])
def index():
    files = get_all_files()
    file_list = [{'code': c, 'name': n, 'size': format_size(s)} for c, n, s in files]
    return render_template('index.html', files=file_list, is_owner=session.get('is_owner', False))

@app.route('/upload', methods=['POST'])
def upload():
    if 'file' not in request.files:
        return 'Tidak ada file yang diupload', 400

    file = request.files['file']
    if file.filename == '':
        return 'Nama file kosong', 400

    code = generate_code()
    saved_name = f"{code}_{file.filename}"
    filepath = os.path.join(UPLOAD_FOLDER, saved_name)
    file.save(filepath)
    filesize = os.path.getsize(filepath)

    conn = sqlite3.connect('files.db')
    conn.execute('INSERT INTO files (code, filename, original_name, filesize) VALUES (?, ?, ?, ?)',
                 (code, saved_name, file.filename, filesize))
    conn.commit()
    conn.close()

    return redirect(url_for('index'))

@app.route('/download/<code>')
def download(code):
    conn = sqlite3.connect('files.db')
    result = conn.execute('SELECT filename, original_name FROM files WHERE code = ?', (code,)).fetchone()
    conn.close()

    if result is None:
        abort(404, description="Link tidak ditemukan")

    filename, original_name = result
    return send_from_directory(UPLOAD_FOLDER, filename, as_attachment=True, download_name=original_name)

@app.route('/delete/<code>', methods=['POST'])
def delete(code):
    if not session.get('is_owner'):
        abort(403)

    conn = sqlite3.connect('files.db')
    result = conn.execute('SELECT filename FROM files WHERE code = ?', (code,)).fetchone()
    if result:
        filepath = os.path.join(UPLOAD_FOLDER, result[0])
        if os.path.exists(filepath):
            os.remove(filepath)
        conn.execute('DELETE FROM files WHERE code = ?', (code,))
        conn.commit()
    conn.close()
    return redirect(url_for('index'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        if request.form.get('password', '') == ADMIN_PASSWORD:
            session['is_owner'] = True
            return redirect(url_for('index'))
        error = 'Password salah'
    return render_template('login.html', error=error)

@app.route('/logout')
def logout():
    session.pop('is_owner', None)
    return redirect(url_for('index'))

init_db()

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
