from flask import Flask, render_template, request, session, redirect, url_for
import mysql.connector
from datetime import datetime
import os 

from mesin_inferensi import hitung_certainty_factor

app = Flask(__name__)
app.secret_key = 'rahasia_skripsi_sistem_pakar_kucing' 
app.config['TEMPLATES_AUTO_RELOAD'] = True 

from markupsafe import Markup

@app.template_filter('nl2br')
def nl2br_filter(s):
    if not s:
        return ""
    
    s = str(Markup.escape(s))
    return Markup(s.replace('\n', '<br>\n'))


DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '',
    'database': 'db_pakar_kucing'
}

def get_db_connection():

    try:
        return mysql.connector.connect(**DB_CONFIG)
    except mysql.connector.Error as err:
        print(f"Error Database: {err}")
        return None


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = get_db_connection()
        if not conn:
            return render_template('login.html', error="Gagal terhubung ke database!")
            
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM tb_users WHERE username=%s AND password=%s", (username, password))
        user = cursor.fetchone()
        
        cursor.close()
        conn.close()
        
     
        if user:
            session['username'] = user['username']
            session['role'] = user['role']
            return redirect(url_for('index'))
            
        return render_template('login.html', error="Username atau Password salah!")
        
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        try:
      
            cursor.execute("INSERT INTO tb_users (username, password, role) VALUES (%s, %s, 'user')", (username, password))
            conn.commit()
            return redirect(url_for('login'))
        except mysql.connector.IntegrityError: 

            return render_template('register.html', error="Username sudah terdaftar, gunakan yang lain!")
        finally:
            cursor.close()
            conn.close()
            
    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear() 
    return redirect(url_for('index'))

@app.route('/ganti-password', methods=['GET', 'POST'])
def ganti_password():
    if 'username' not in session: 
        return redirect(url_for('login'))
        
    if request.method == 'POST':
        new_password = request.form['new_password']
        
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE tb_users SET password=%s WHERE username=%s", (new_password, session['username']))
        conn.commit()
        
        cursor.close()
        conn.close()
        return redirect(url_for('index'))
        
    return render_template('ganti_password.html')



@app.route('/admin')
def admin():
  
    if session.get('role') != 'admin': 
        return redirect(url_for('index'))
        
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM tb_penyakit")
    penyakit = cursor.fetchall()
    
    cursor.execute("SELECT * FROM tb_gejala")
    gejala = cursor.fetchall()
    
   
    query_aturan = """
        SELECT a.kode_penyakit, a.kode_gejala, p.nama_penyakit, g.nama_gejala, a.mb, a.md
        FROM tb_aturan a
        JOIN tb_penyakit p ON a.kode_penyakit = p.kode_penyakit
        JOIN tb_gejala g ON a.kode_gejala = g.kode_gejala
        ORDER BY a.kode_penyakit ASC
    """
    cursor.execute(query_aturan)
    aturan = cursor.fetchall()
    
    cursor.close()
    conn.close()
    return render_template('admin.html', penyakit=penyakit, gejala=gejala, aturan=aturan)


@app.route('/admin/tambah_penyakit', methods=['POST'])
def tambah_penyakit():
    if session.get('role') == 'admin':
        kode = request.form['kode']
        nama = request.form['nama']
        desk = request.form['deskripsi']
        sol = request.form['solusi']
        nama_file_gambar = f"{kode}.jpg"
        
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO tb_penyakit (kode_penyakit, nama_penyakit, deskripsi, solusi, gambar) VALUES (%s, %s, %s, %s, %s)", (kode, nama, desk, sol, nama_file_gambar))
        conn.commit()
        cursor.close()
        conn.close()
        

        file = request.files.get('gambar')
        if file and file.filename != '': 
            file.save(os.path.join('static', nama_file_gambar))
            
    return redirect(url_for('admin'))

@app.route('/admin/tambah_gejala', methods=['POST'])
def tambah_gejala():
    if session.get('role') == 'admin':
        kode = request.form['kode_gejala']
        nama = request.form['nama_gejala']
        nama_file_gambar = f"{kode}.jpg"
        
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO tb_gejala (kode_gejala, nama_gejala, gambar) VALUES (%s, %s, %s)", (kode, nama, nama_file_gambar))
        conn.commit()
        cursor.close()
        conn.close()


        file = request.files.get('gambar_gejala')
        if file and file.filename != '': 
            file.save(os.path.join('static', nama_file_gambar))
            
    return redirect(url_for('admin'))

@app.route('/admin/edit_penyakit', methods=['POST'])
def edit_penyakit():
    if session.get('role') == 'admin':
        kode = request.form['kode']
        nama = request.form['nama']
        desk = request.form['deskripsi']
        sol = request.form['solusi']
        
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE tb_penyakit SET nama_penyakit=%s, deskripsi=%s, solusi=%s WHERE kode_penyakit=%s", (nama, desk, sol, kode))
        conn.commit()
        
        file = request.files.get('gambar')
        if file and file.filename != '': 
            file.save(os.path.join('static', f"{kode}.jpg"))
            
        cursor.close()
        conn.close()
    return redirect(url_for('admin'))

@app.route('/admin/edit_gejala', methods=['POST'])
def edit_gejala():
    if session.get('role') == 'admin':
        kode = request.form['kode_gejala']
        nama = request.form['nama_gejala']
        
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE tb_gejala SET nama_gejala=%s WHERE kode_gejala=%s", (nama, kode))
        conn.commit()
        
        file = request.files.get('gambar_gejala')
        if file and file.filename != '': 
            file.save(os.path.join('static', f"{kode}.jpg"))

        cursor.close()
        conn.close()
    return redirect(url_for('admin'))

@app.route('/admin/edit_aturan', methods=['POST'])
def edit_aturan():
    if session.get('role') == 'admin':
        kp = request.form['kode_penyakit']
        kg = request.form['kode_gejala']
        mb = float(request.form['mb'])
        md = float(request.form['md'])
        
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE tb_aturan SET mb=%s, md=%s WHERE kode_penyakit=%s AND kode_gejala=%s", (mb, md, kp, kg))
        conn.commit()
        cursor.close()
        conn.close()
    return redirect(url_for('admin'))

@app.route('/admin/hapus_penyakit/<code>')
def hapus_penyakit(code):
    if session.get('role') == 'admin':
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM tb_aturan WHERE kode_penyakit=%s", (code,))
        cursor.execute("DELETE FROM tb_penyakit WHERE kode_penyakit=%s", (code,))
        conn.commit()
        cursor.close()
        conn.close()
    return redirect(url_for('admin'))

@app.route('/admin/hapus_gejala/<code>')
def hapus_gejala(code):
    if session.get('role') == 'admin':
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM tb_aturan WHERE kode_gejala=%s", (code,))
        cursor.execute("DELETE FROM tb_gejala WHERE kode_gejala=%s", (code,))
        conn.commit()
        cursor.close()
        conn.close()
    return redirect(url_for('admin'))

@app.route('/admin/hapus_aturan/<kp>/<kg>')
def hapus_aturan(kp, kg):
    if session.get('role') == 'admin':
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM tb_aturan WHERE kode_penyakit=%s AND kode_gejala=%s", (kp, kg))
        conn.commit()
        cursor.close()
        conn.close()
    return redirect(url_for('admin'))


# ==========================================
# 4. SISTEM PAKAR (MESIN INFERENSI DIAGNOSIS)
# ==========================================
@app.route('/diagnosis', methods=['GET', 'POST'])
def diagnosis():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Ambil seluruh Basis Pengetahuan
    cursor.execute("SELECT * FROM tb_gejala")
    semua_gejala = cursor.fetchall()
    
    cursor.execute("SELECT * FROM tb_aturan")
    semua_aturan = cursor.fetchall()
    
    # Reset sesi diagnosis jika user baru memulai atau klik 'Ulangi'
    if 'jawaban_user' not in session or request.args.get('reset') or session.get('diagnosis_selesai'):
        session['jawaban_user'] = {}
        session['riwayat_pertanyaan'] = []
        session['diagnosis_selesai'] = False
        
    jawaban_user = session['jawaban_user']
    riwayat = session['riwayat_pertanyaan']
    
    # Tangkap input form jawaban dari user
    if request.method == 'POST':
        kode_gejala = request.form.get('kode_gejala')
        bobot_jawaban = float(request.form.get('jawaban', 0))
        
        # Simpan ke memori sementara
        jawaban_user[kode_gejala] = bobot_jawaban
        if kode_gejala not in riwayat: 
            riwayat.append(kode_gejala)
            
        session['jawaban_user'] = jawaban_user
        session['riwayat_pertanyaan'] = riwayat
        return redirect(url_for('diagnosis'))
        
    # -- PROSES HITUNG CERTAINTY FACTOR --
    cf_hasil = hitung_certainty_factor(jawaban_user, semua_aturan)
    gejala_next = None 
    stop_diagnosis = False
    
    # Ambil penyakit yang sudah mulai memiliki nilai CF (persentase > 0)
    penyakit_terdeteksi = [p for p in cf_hasil if p['persentase'] > 0]
    
    # FASE 2 & 3: KALKULASI & KONFIRMASI (Sudah ada penyakit yang dicurigai)
    if penyakit_terdeteksi:
        penyakit_top = penyakit_terdeteksi[0]
        kp_top = penyakit_top['kode_penyakit']
        
        aturan_terkait = [a for a in semua_aturan if a['kode_penyakit'] == kp_top]
        
        aturan_terkait.sort(key=lambda x: float(x['mb'] or 0), reverse=True)
       
        for aturan in aturan_terkait:
            kg = aturan['kode_gejala']
            if kg not in jawaban_user:
                gejala_next = next((g for g in semua_gejala if g['kode_gejala'] == kg), None)
                break
  
    # FASE 1: INISIASI (Belum ada penyakit terdeteksi sama sekali)
    else:
        # Hitung frekuensi kemunculan setiap gejala di basis pengetahuan (tb_aturan)
        frekuensi_gejala = {}
        for a in semua_aturan:
            kg = a['kode_gejala']
            frekuensi_gejala[kg] = frekuensi_gejala.get(kg, 0) + 1
            
        gejala_terurut = sorted(semua_gejala, key=lambda x: frekuensi_gejala.get(x['kode_gejala'], 0), reverse=True)

        for g in gejala_terurut:
            if g['kode_gejala'] not in jawaban_user:
                gejala_next = g
                break
                
    if not gejala_next:
        stop_diagnosis = True
  

    # -- KESIMPULAN HASIL DIAGNOSIS --
    if stop_diagnosis:
        penyakit_tertinggi = None
        
        # Ambil detail penyakit tertinggi jika bobot CF > 0
        if cf_hasil and cf_hasil[0]['persentase'] > 0:
            hasil_akhir = cf_hasil[0]
            cursor.execute("SELECT * FROM tb_penyakit WHERE kode_penyakit=%s", (hasil_akhir['kode_penyakit'],))
            row = cursor.fetchone()
            if row:
                img_path = row['gambar'] if row.get('gambar') else None
                if img_path and (img_path.strip() == '' or img_path.strip() == 'default.jpg'):
                    img_path = None

                penyakit_tertinggi = {
                    'kode_penyakit': row['kode_penyakit'],
                    'nama_penyakit': row['nama_penyakit'],
                    'deskripsi': row['deskripsi'],
                    'solusi': row['solusi'],
                    'gambar': img_path,
                    'persentase': hasil_akhir['persentase']
                }
                
            # Simpan otomatis ke Riwayat jika user sedang login
            if 'username' in session and not session.get('diagnosis_selesai'):
                try:
                    tgl = datetime.today().strftime('%Y-%m-%d %H:%M:%S')
                    cursor.execute(
                        "INSERT INTO tb_riwayat (username, tanggal, hasil_penyakit, nilai_cf) VALUES (%s, %s, %s, %s)", 
                        (session['username'], tgl, penyakit_tertinggi['nama_penyakit'], penyakit_tertinggi['persentase'])
                    )
                    conn.commit()
                except Exception as e: 
                    print("Gagal menyimpan riwayat:", e)
                    
        session['diagnosis_selesai'] = True
        cursor.close()
        conn.close()
        return render_template('diagnosis.html', selesai=True, penyakit_tertinggi=penyakit_tertinggi)
        
    # Validasi gambar untuk HTML (Sembunyikan kotak gambar jika kolom gambar bernilai None)
    if gejala_next:
        img_gejala = gejala_next.get('gambar')
        if img_gejala:
            if img_gejala.strip() == '' or img_gejala.strip() == 'default.jpg' or not os.path.exists(os.path.join('static', str(img_gejala))):
                gejala_next['gambar'] = None
        else:
            gejala_next['gambar'] = None
            
    cursor.close()
    conn.close()
    return render_template('diagnosis.html', selesai=False, gejala=gejala_next, step=len(riwayat)+1)

# 5. HALAMAN STATIS & RIWAYAT
@app.route('/')
def index(): 
    return render_template('index.html')

@app.route('/about')
def about(): 
    return render_template('about.html')

@app.route('/faq')
def faq(): 
    return render_template('faq.html')

@app.route('/riwayat')
def riwayat():
    if 'username' not in session: 
        return redirect(url_for('login'))
        
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    if session['role'] == 'admin':
        cursor.execute("SELECT * FROM tb_riwayat ORDER BY id_riwayat DESC")
    else:
        cursor.execute("SELECT * FROM tb_riwayat WHERE username=%s ORDER BY id_riwayat DESC", (session['username'],))
        
    riwayat_data = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('riwayat.html', riwayat=riwayat_data)

@app.route('/skin-conditions')
def skin_conditions():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    cursor.execute("SELECT * FROM tb_penyakit")
    penyakit_data = cursor.fetchall()
    
    cursor.execute("SELECT a.kode_penyakit, g.nama_gejala FROM tb_aturan a JOIN tb_gejala g ON a.kode_gejala=g.kode_gejala")
    aturan_data = cursor.fetchall()
    
    gejala_dict = {}
    for row in aturan_data:
        if row['kode_penyakit'] not in gejala_dict: 
            gejala_dict[row['kode_penyakit']] = []
        gejala_dict[row['kode_penyakit']].append(row['nama_gejala'])
        
    for p in penyakit_data:
        p['gejala_list'] = gejala_dict.get(p['kode_penyakit'], [])
        if not p.get('deskripsi'): 
            p['deskripsi'] = "Deskripsi belum tersedia."
            
    cursor.close()
    conn.close()
    return render_template('skin_conditions.html', daftar_penyakit=penyakit_data)


if __name__ == '__main__': 
    app.run(host='0.0.0.0', port=5000, debug=True)