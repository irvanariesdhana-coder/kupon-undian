from flask import Flask, request, render_template, send_file, session, redirect, url_for, Response
import sqlite3
from fpdf import FPDF
import random
from datetime import datetime
import csv
from io import StringIO

app = Flask(__name__)
app.secret_key = 'gp2025'

# Inisialisasi database
def init_db():
    conn = sqlite3.connect('kupon.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS transaksi
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, timestamp TEXT, kode_transaksi TEXT,
                  nama_customer TEXT, nama_agen TEXT, kantor_cabang TEXT, unit_transaksi TEXT,
                  tanggal_transaksi TEXT, nominal_transaksi INTEGER, jenis_transaksi TEXT, jumlah_kupon INTEGER)''')
    c.execute('''CREATE TABLE IF NOT EXISTS kupon
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, kode_transaksi TEXT, nomor_kupon TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS options
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, kategori TEXT, value TEXT)''')
    c.execute("INSERT OR IGNORE INTO options (kategori, value) VALUES ('kantor_cabang', 'Cabang Jakarta')")
    c.execute("INSERT OR IGNORE INTO options (kategori, value) VALUES ('kantor_cabang', 'Cabang Surabaya')")
    c.execute("INSERT OR IGNORE INTO options (kategori, value) VALUES ('jenis_transaksi', 'Cash')")
    c.execute("INSERT OR IGNORE INTO options (kategori, value) VALUES ('jenis_transaksi', 'Kredit')")
    conn.commit()
    conn.close()

# Route untuk login
def login_required(f):
    def wrap(*args, **kwargs):
        if 'logged_in' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    wrap.__name__ = f.__name__
    return wrap

# Route untuk form
@app.route('/', methods=['GET', 'POST'])
def form():
    conn = sqlite3.connect('kupon.db')
    c = conn.cursor()
    if request.method == 'POST':
        nama_customer = request.form['nama_customer']
        nama_agen = request.form['nama_agen']
        kantor_cabang = request.form['kantor_cabang']
        unit_transaksi = request.form['unit_transaksi']
        tanggal_transaksi = request.form['tanggal_transaksi']
        nominal_transaksi = int(request.form['nominal_transaksi'])
        jenis_transaksi = request.form['jenis_transaksi']
        jumlah_kupon = nominal_transaksi // 100_000_000
        kode_transaksi = str(random.randint(10000000, 99999999))
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        c.execute('''INSERT INTO transaksi (timestamp, kode_transaksi, nama_customer, nama_agen,
                     kantor_cabang, unit_transaksi, tanggal_transaksi, nominal_transaksi,
                     jenis_transaksi, jumlah_kupon)
                     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                  (timestamp, kode_transaksi, nama_customer, nama_agen, kantor_cabang,
                   unit_transaksi, tanggal_transaksi, nominal_transaksi, jenis_transaksi, jumlah_kupon))
        c.execute('SELECT MAX(nomor_kupon) FROM kupon')
        last_kupon = c.fetchone()[0]
        last_num = 0 if last_kupon is None else int(last_kupon)
        for i in range(jumlah_kupon):
            nomor_kupon = str(last_num + i + 1).zfill(6)
            c.execute('INSERT INTO kupon (kode_transaksi, nomor_kupon) VALUES (?, ?)',
                      (kode_transaksi, nomor_kupon))
        conn.commit()
        conn.close()
        pdf = FPDF(unit='mm', format=(105, 148)) # Ukuran A6
        c = sqlite3.connect('kupon.db').cursor()
        c.execute('SELECT nomor_kupon FROM kupon WHERE kode_transaksi = ?', (kode_transaksi,))
        for row in c.fetchall():
            nomor_kupon = row[0]
            pdf.add_page()
            pdf.image('kupon_undian.png', x=0, y=0, w=105, h=148)
            pdf.set_font('Arial', '', 8) # Font ukuran 8 pt default
            # Nomor Kupon (bold)
            pdf.set_xy(20, 20) # Top indent 20 mm
            pdf.set_font('Arial', 'B', 8) # Bold
            pdf.multi_cell(80, 7, f'Nomor Kupon: {nomor_kupon}', 0, 0, 'L')
            pdf.set_font('Arial', '', 8) # Kembali ke normal
            y = pdf.get_y()
            # Nama (bold)
            pdf.set_xy(20, y)
            pdf.set_font('Arial', 'B', 8) # Bold
            pdf.multi_cell(80, 7, f'Nama: {nama_customer}', 0, 0, 'L')
            pdf.set_font('Arial', '', 8) # Kembali ke normal
            y = max(y, pdf.get_y())
            # Agen
            pdf.set_xy(20, y)
            pdf.multi_cell(80, 7, f'Agen: {nama_agen}', 0, 0, 'L')
            y = max(y, pdf.get_y())
            # Cabang
            pdf.set_xy(20, y)
            pdf.multi_cell(80, 7, f'Cabang: {kantor_cabang}', 0, 0, 'L')
            y = max(y, pdf.get_y())
            # Unit
            pdf.set_xy(20, y)
            pdf.multi_cell(80, 7, f'Unit: {unit_transaksi}', 0, 0, 'L')
            y = max(y, pdf.get_y())
            # Tanggal
            pdf.set_xy(20, y)
            pdf.multi_cell(80, 7, f'Tanggal: {tanggal_transaksi}', 0, 0, 'L')
            y = max(y, pdf.get_y())
            # Nominal
            pdf.set_xy(20, y)
            pdf.multi_cell(80, 7, f'Nominal: Rp {nominal_transaksi:,}', 0, 0, 'L')
            y = max(y, pdf.get_y())
            # Cara Bayar
            pdf.set_xy(20, y)
            pdf.multi_cell(80, 7, f'Cara Bayar: {jenis_transaksi}', 0, 0, 'L')
            y = max(y, pdf.get_y())
        safe_nama_customer = nama_customer.replace(' ', '_') # Ganti spasi dengan underscore
        pdf_output = f'kupon_{kode_transaksi}_{safe_nama_customer}.pdf'
        pdf.output(pdf_output)
        c.close()
        return send_file(pdf_output, as_attachment=True)
    c.execute("SELECT value FROM options WHERE kategori = 'kantor_cabang'")
    kantor_cabang = [row[0] for row in c.fetchall()]
    c.execute("SELECT value FROM options WHERE kategori = 'jenis_transaksi'")
    jenis_transaksi = [row[0] for row in c.fetchall()]
    conn.close()
    return render_template('form.html', kantor_cabang=kantor_cabang, jenis_transaksi=jenis_transaksi)

# Route untuk admin
@app.route('/admin', methods=['GET', 'POST'])
@login_required
def admin():
    conn = sqlite3.connect('kupon.db')
    c = conn.cursor()
    if request.method == 'POST':
        kategori = request.form['kategori']
        value = request.form['value']
        c.execute('INSERT INTO options (kategori, value) VALUES (?, ?)', (kategori, value))
        conn.commit()
    conn.close()
    return render_template('admin.html')

# Route untuk database
@app.route('/database')
@login_required
def view_database():
    conn = sqlite3.connect('kupon.db')
    c = conn.cursor()
    c.execute('''SELECT k.id, k.kode_transaksi, k.nomor_kupon, t.nama_customer, t.nama_agen
                 FROM kupon k
                 LEFT JOIN transaksi t ON k.kode_transaksi = t.kode_transaksi''')
    kupon = c.fetchall()
    c.execute('SELECT * FROM transaksi')
    transaksi = c.fetchall()
    conn.close()
    return render_template('database.html', transaksi=transaksi, kupon=kupon)

# Route untuk login
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        if request.form['username'] == 'admin' and request.form['password'] == 'password123':
            session['logged_in'] = True
            return redirect(url_for('form'))
    return '''
    <form method="POST">
        Username: <input type="text" name="username"><br>
        Password: <input type="password" name="password"><br>
        <input type="submit" value="Login">
    </form>
    '''

@app.route('/logout')
def logout():
    session.pop('logged_in', None)
    return redirect(url_for('login'))

# Route untuk hapus data transaksi
@app.route('/delete_transaksi/<kode_transaksi>', methods=['POST'])
@login_required
def delete_transaksi(kode_transaksi):
    conn = sqlite3.connect('kupon.db')
    c = conn.cursor()
    # Hapus kupon terkait
    c.execute('DELETE FROM kupon WHERE kode_transaksi = ?', (kode_transaksi,))
    # Hapus transaksi
    c.execute('DELETE FROM transaksi WHERE kode_transaksi = ?', (kode_transaksi,))
    conn.commit()
    conn.close()
    return redirect(url_for('view_database'))

# Route untuk export transaksi to CSV
@app.route('/export_transaksi')
@login_required
def export_transaksi():
    conn = sqlite3.connect('kupon.db')
    c = conn.cursor()
    c.execute('SELECT * FROM transaksi')
    transaksi = c.fetchall()
    conn.close()
    si = StringIO()
    csv_writer = csv.writer(si)
    csv_writer.writerow(['ID', 'Timestamp', 'Kode Transaksi', 'Nama Customer', 'Nama Agen', 'Kantor Cabang', 'Unit Transaksi', 'Tanggal Transaksi', 'Nominal Transaksi', 'Jenis Transaksi', 'Jumlah Kupon'])
    csv_writer.writerows(transaksi)
    output = si.getvalue()
    si.close()
    return Response(output, mimetype="text/csv", headers={"Content-Disposition": "attachment;filename=transaksi.csv"})

# Route untuk export kupon to CSV
@app.route('/export_kupon')
@login_required
def export_kupon():
    conn = sqlite3.connect('kupon.db')
    c = conn.cursor()
    c.execute('''SELECT k.id, k.kode_transaksi, k.nomor_kupon, t.nama_customer, t.nama_agen
                 FROM kupon k
                 LEFT JOIN transaksi t ON k.kode_transaksi = t.kode_transaksi''')
    kupon = c.fetchall()
    conn.close()
    si = StringIO()
    csv_writer = csv.writer(si)
    csv_writer.writerow(['ID', 'Kode Transaksi', 'Nomor Kupon', 'Nama', 'Agen'])
    csv_writer.writerows(kupon)
    output = si.getvalue()
    si.close()
    return Response(output, mimetype="text/csv", headers={"Content-Disposition": "attachment;filename=kupon.csv"})

if __name__ == '__main__':
    init_db()
    app.run(debug=True)