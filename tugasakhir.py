import streamlit as st
import hashlib, os, base64, io, random
from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import padding as sym_padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend
from PIL import Image
import numpy as np
import mysql.connector

# CONFIG DB
DB_CONFIG = {
    "host": os.environ.get("DB_HOST", "localhost"),
    "user": os.environ.get("DB_USER", "root"),
    "password": os.environ.get("DB_PASS", ""),
    "database": os.environ.get("DB_NAME", "transfer_agent1"),
}

# UTILS
def xor_encrypt_decrypt(text: str, key: str) -> str:
    if not text:
        return ""
    key_bytes = key.encode('utf-8')
    text_bytes = text.encode('latin1', errors='ignore')
    result = bytes([b ^ key_bytes[i % len(key_bytes)] for i, b in enumerate(text_bytes)])
    return result.decode('latin1', errors='ignore')

def sha512_256(data: bytes) -> bytes:
    return hashlib.sha512(data).digest()[:32]

def derive_key_from_fernet_key(fernet_key: str) -> bytes:
    digest = sha512_256(fernet_key.encode())
    return base64.urlsafe_b64encode(digest)

# VIGENERE + FERNET
def vigenere_encrypt(text, key):
    encrypted = ""
    if key is None or key == "":
        return text
    key_int = [ord(c) for c in key]
    for i, ch in enumerate(text):
        encrypted += chr((ord(ch) + key_int[i % len(key)]) % 256)
    return encrypted

def vigenere_decrypt(text, key):
    decrypted = ""
    if key is None or key == "":
        return text
    key_int = [ord(c) for c in key]
    for i, ch in enumerate(text):
        decrypted += chr((ord(ch) - key_int[i % len(key)]) % 256)
    return decrypted

def encrypt_vig_then_fernet(plaintext: str, fernet_pass: str, vig_key: str) -> str:
    if plaintext is None:
        return None
    vig = vigenere_encrypt(plaintext, vig_key)
    key = derive_key_from_fernet_key(fernet_pass)
    f = Fernet(key)
    return f.encrypt(vig.encode('latin1')).decode()

def decrypt_fernet_then_vig(token: str, fernet_pass: str, vig_key: str) -> str:
    if token is None:
        return None
    key = derive_key_from_fernet_key(fernet_pass)
    f = Fernet(key)
    try:
        vig_bytes = f.decrypt(token.encode())
        vig_text = vig_bytes.decode('latin1')
        return vigenere_decrypt(vig_text, vig_key)
    except InvalidToken:
        raise

def generate_decrypt_code(fernet_pass: str, vig_key: str) -> str:
    combined = f"{fernet_pass}::{vig_key}"
    return base64.urlsafe_b64encode(combined.encode()).decode()

def parse_decrypt_code(code: str):
    try:
        decoded = base64.urlsafe_b64decode(code.encode()).decode()
        f,p = decoded.split("::",1)
        return f,p
    except Exception:
        return None, None

def hash_code(code: str) -> str:
    return hashlib.sha256(code.encode()).hexdigest()

# AES-128-CBC FILE
def derive_aes128_key(fernet_key: str) -> bytes:
    return hashlib.sha256(fernet_key.encode()).digest()[:16]

def encrypt_file_aes128(data: bytes, fernet_key: str) -> bytes:
    key = derive_aes128_key(fernet_key)
    iv = os.urandom(16)
    padder = sym_padding.PKCS7(128).padder()
    padded = padder.update(data) + padder.finalize()
    cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
    encryptor = cipher.encryptor()
    ct = encryptor.update(padded) + encryptor.finalize()
    return iv + ct

def decrypt_file_aes128(iv_ct: bytes, fernet_key: str) -> bytes:
    key = derive_aes128_key(fernet_key)
    iv = iv_ct[:16]
    ct = iv_ct[16:]
    cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
    decryptor = cipher.decryptor()
    padded = decryptor.update(ct) + decryptor.finalize()
    unpadder = sym_padding.PKCS7(128).unpadder()
    data = unpadder.update(padded) + unpadder.finalize()
    return data

# DB CONNECTION
def get_connection():
    return mysql.connector.connect(
        host=DB_CONFIG['host'],
        user=DB_CONFIG['user'],
        password=DB_CONFIG['password'],
        database=DB_CONFIG['database'],
        autocommit=True
    )

# SESSION & LOGIN
st.set_page_config(page_title="Secure Transfer Agency", layout="wide")
for k,v in {"logged_in":False, "username":None, "role":None, "user_id":None}.items():
    if k not in st.session_state:
        st.session_state[k] = v


def add_bg_from_local(image_file):
    with open(image_file, "rb") as f:
        data = f.read()
    encoded = base64.b64encode(data).decode()
    st.markdown(
        f"""
        <style>
        .stApp {{
            background-image: url("data:image/jpg;base64,{encoded}");
            background-size: cover;
            background-position: center;
            background-attachment: fixed;
        }}
        </style>
        """,
        unsafe_allow_html=True
    )

add_bg_from_local("foto.jpg")


def check_db_credentials(username, password):
    try:
        conn = get_connection(); cur = conn.cursor(dictionary=True)
        hashed_password = hashlib.new("sha512_256", password.encode()).hexdigest()
        cur.execute("SELECT * FROM agents WHERE username=%s AND password=%s", (username, hashed_password))
        row = cur.fetchone(); cur.close(); conn.close(); return row
    except Exception:
        return None

if not st.session_state.logged_in:
    st.title("STRIKE-Login")
    st.subheader('Secure Transfer and Information Key Encryption')
    username = st.text_input("Username")
    password = st.text_input("Password", type="password")
    if st.button("Login"):
        user = check_db_credentials(username, password)
        if username == 'admin' and password == 'admin123':
            st.session_state.logged_in = True
            st.session_state.username = 'admin'
            st.session_state.role = 'admin'
            st.session_state.user_id = 0
            st.success('Logged in as static admin')
            st.rerun()
        if user:
            st.session_state.logged_in = True
            st.session_state.username = user['username']
            st.session_state.role = user.get('role','agen')
            st.session_state.user_id = user['id']
            st.success(f"Welcome {user.get('nama_lengkap') or user['username']}")
            st.rerun()
        else:
            st.error('Invalid credentials')
    st.stop()

st.sidebar.success(f"Logged in as: {st.session_state.username} ({st.session_state.role})")
if st.sidebar.button('Logout'):
    for k in ['logged_in','username','role','user_id']:
        st.session_state.pop(k, None)
    st.rerun()

# MENU
menu = st.sidebar.radio('Menu', ['Secure Transfer (Text)','Steganografi (Gambar)','Enkripsi File','Transfer Logs','Manage Agents'])

# MANAGE AGENTS
if menu == 'Manage Agents':
    st.title('Manage Agents (Admin)')
    if st.session_state.role != 'admin':
        st.warning('Only admin allowed'); st.stop()
    with st.form('add_agent'):
        uname = st.text_input('Username')
        pwd = st.text_input('Password', type='password')
        nama = st.text_input('Nama Lengkap')
        klub = st.text_input('Klub Asal')
        jab = st.text_input('Jabatan')
        role_sel = st.selectbox('Role', ['agen','admin'])
        xor_key = "kriptoasikbanget" 
        if st.form_submit_button('Tambah Agent'):
            if not (uname and pwd):
                st.error('Username & password required')
            else:
                try:
                    enc_klub = xor_encrypt_decrypt(klub, xor_key)
                    enc_nama = xor_encrypt_decrypt(nama, xor_key)
                    enc_klub = xor_encrypt_decrypt(klub, xor_key)
                    enc_jab = xor_encrypt_decrypt(jab, xor_key)
                    conn = get_connection(); cur = conn.cursor()
                    cur.execute(
                        "INSERT INTO agents (username, password, nama_lengkap, klub_asal, jabatan, role) VALUES (%s,%s,%s,%s,%s,%s)",
                        (uname, hashlib.new("sha512_256", pwd.encode()).hexdigest(), enc_nama, enc_klub, enc_jab, role_sel)
                    )

                    conn.commit(); cur.close(); conn.close()
                    st.success('Agent ditambahkan (klub terenkripsi di DB)')
                except mysql.connector.IntegrityError:
                    st.error('Username sudah ada')
                except Exception as e:
                    st.error(f'Gagal tambah agent: {e}')
    # tampilkan agents dengan decrypt klub_asal
    try:
        conn = get_connection(); cur = conn.cursor(dictionary=True)
        cur.execute('SELECT id, username, nama_lengkap, klub_asal, jabatan, role, created_at FROM agents ORDER BY id ASC')
        rows = cur.fetchall(); cur.close(); conn.close()
        for r in rows:
            r['nama_lengkap'] = xor_encrypt_decrypt(r['nama_lengkap'], xor_key) if r.get('nama_lengkap') else ''
            r['klub_asal'] = xor_encrypt_decrypt(r['klub_asal'], xor_key) if r.get('klub_asal') else ''
            r['jabatan'] = xor_encrypt_decrypt(r['jabatan'], xor_key) if r.get('jabatan') else ''
        st.dataframe(rows, use_container_width=True)
    except Exception as e:
        st.error(f'Gagal ambil agents: {e}')
    st.stop()

# Secure Transfer (Text)
if menu == 'Secure Transfer (Text)':
    st.title('STRIKE')
    st.subheader('Secure Transfer and Information Key Encryption')
    tab1, tab2 = st.tabs(['Enkripsi & Simpan','Dekripsi (Kode wajib, ID opsional)'])

    with tab1:
        pemain = st.text_input('Nama Pemain')
        klub_tujuan = st.text_input('Klub Tujuan')
        harga = st.text_input('Harga Transfer')
        keterangan = st.text_area('Keterangan (opsional)')
        vigenere_key = st.text_input('Kunci Vigenère')
        fernet_pass = st.text_input('Fernet Key (untuk super-encrypt)')
        # receiver options
        try:
            conn = get_connection(); cur = conn.cursor(dictionary=True)
            cur.execute('SELECT id, username, nama_lengkap FROM agents WHERE id != %s', (st.session_state.user_id,))
            opts = cur.fetchall(); cur.close(); conn.close()
        except Exception:
            opts = []
        receiver_map = {'(none)': None}
        for a in opts:
            # pastikan aman dari karakter non-UTF8
            nama = (a.get('nama_lengkap') or '').encode('utf-8', 'ignore').decode('utf-8', 'ignore')
            username = (a.get('username') or '').encode('utf-8', 'ignore').decode('utf-8', 'ignore')
            label = f"{a['id']} - {username}"  
            receiver_map[label] = a['id']
        receiver_choice = st.selectbox('Kirim ke (optional)', options=list(receiver_map.keys()))
        receiver_id = receiver_map.get(receiver_choice)
        if st.button('🔒 Enkripsi & Simpan'):
            if not (fernet_pass and vigenere_key): st.error('KODE Dekripsi (derived) diperlukan melalui memasukkan kedua kunci'); st.stop()
            try:
                enc_pemain = encrypt_vig_then_fernet(pemain, fernet_pass, vigenere_key) if pemain else None
                enc_klub = encrypt_vig_then_fernet(klub_tujuan, fernet_pass, vigenere_key) if klub_tujuan else None
                enc_harga = encrypt_vig_then_fernet(str(harga), fernet_pass, vigenere_key) if harga else None
                enc_ket = encrypt_vig_then_fernet(keterangan, fernet_pass, vigenere_key) if keterangan else None
                decrypt_code = generate_decrypt_code(fernet_pass, vigenere_key)
                decrypt_code_hash = hash_code(decrypt_code)
                conn = get_connection(); cur = conn.cursor()
                cur.execute("INSERT INTO transfer_logs (agent_id, receiver_id, pemain_encrypted, klub_tujuan_encrypted, harga_encrypted, keterangan_encrypted, aksi, algoritma, decrypt_code_hash) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)", (st.session_state.user_id, receiver_id, enc_pemain, enc_klub, enc_harga, enc_ket, 'enkripsi', 'Vigenere+Fernet', decrypt_code_hash))
                conn.commit(); cur.close(); conn.close()
                st.success('Tersimpan. SIMPAN kode dekripsi di bawah dengan aman (dibutuhkan untuk dekripsi).')
                st.code(decrypt_code)
            except Exception as e:
                st.error(f'Gagal simpan: {e}')

    with tab2:
        st.info('KODE dekripsi wajib. Record ID optional. Jika ID kosong, sistem akan mencari record yang cocok berdasarkan KODE (dan hak akses).')
        rec_id = st.number_input('Record ID (opsional)', min_value=0, value=0, step=1)
        rec_code = st.text_input('KODE Dekripsi (wajib)')
        vigenere_key = st.text_input('Masukkan Kunci Vigenère')
        fernet_pass = st.text_input('Masukkan Fernet Key')

        if st.button('🔓 Dekripsi'):
            if not (rec_code and fernet_pass and vigenere_key):
                st.error('KODE dekripsi, Fernet Pass, dan Kunci Vigenère wajib diisi')
                st.stop()

            conn = get_connection(); cur = conn.cursor(dictionary=True)
            is_admin = (st.session_state.role == 'admin')
            code_hash = hash_code(rec_code)
            row = None

            try:
                # cari record
                if rec_id and rec_id > 0:
                    cur.execute('SELECT * FROM transfer_logs WHERE id=%s', (rec_id,))
                    cand = cur.fetchone()
                    if not cand:
                        st.error('Record tidak ditemukan'); st.stop()
                    # cek akses
                    if not is_admin and (cand['agent_id'] != st.session_state.user_id and (cand.get('receiver_id') != st.session_state.user_id)):
                        st.error('Tidak punya akses ke record ini'); st.stop()
                    if cand.get('decrypt_code_hash') and cand['decrypt_code_hash'] != code_hash:
                        st.error('KODE dekripsi tidak cocok untuk record ini'); st.stop()
                    row = cand
                else:
                    # cari berdasar hash kode dan akses
                    if is_admin:
                        cur.execute('SELECT * FROM transfer_logs WHERE decrypt_code_hash=%s ORDER BY waktu DESC LIMIT 1', (code_hash,))
                    else:
                        cur.execute('SELECT * FROM transfer_logs WHERE decrypt_code_hash=%s AND (agent_id=%s OR receiver_id=%s) ORDER BY waktu DESC LIMIT 1', (code_hash, st.session_state.user_id, st.session_state.user_id))
                    row = cur.fetchone()
                    if not row:
                        st.error('Tidak ada record cocok untuk kode ini (atau akses ditolak)'); st.stop()

                # verifikasi kombinasi key terhadap kode
                recombined = generate_decrypt_code(fernet_pass, vigenere_key)
                if hash_code(recombined) != code_hash:
                    st.error('Kombinasi kunci tidak sesuai dengan kode dekripsi ini')
                    st.stop()

                # dekripsi data
                dec_pemain = decrypt_fernet_then_vig(row['pemain_encrypted'], fernet_pass, vigenere_key) if row.get('pemain_encrypted') else ''
                dec_klub = decrypt_fernet_then_vig(row['klub_tujuan_encrypted'], fernet_pass, vigenere_key) if row.get('klub_tujuan_encrypted') else ''
                dec_harga = decrypt_fernet_then_vig(row['harga_encrypted'], fernet_pass, vigenere_key) if row.get('harga_encrypted') else ''
                dec_ket = decrypt_fernet_then_vig(row['keterangan_encrypted'], fernet_pass, vigenere_key) if row.get('keterangan_encrypted') else ''

                st.markdown(f"*Nama Pemain:* {dec_pemain}")
                st.markdown(f"*Klub Tujuan:* {dec_klub}")
                st.markdown(f"*Harga:* {dec_harga}")
                st.markdown('*Keterangan:*')
                st.write(dec_ket)
                st.success('Dekripsi berhasil (kunci dan kode cocok)')
            except InvalidToken:
                st.error('Kunci salah atau token tidak cocok')
            except Exception as e:
                st.error(f'Gagal dekripsi: {e}')
            finally:
                cur.close(); conn.close()

# Steganography (LSB plain)
elif menu == 'Steganografi (Gambar)':
    st.title('Steganografi — LSB Matching')
    tab1, tab2 = st.tabs(['Embed (plain LSB)','Extract'])
    with tab1:
        img_file = st.file_uploader('Pilih gambar PNG', type=['png'])
        secret_msg = st.text_area('Pesan plaintext')
        key = st.text_input('Kunci Stegano')
        
        if st.button('Embed ke gambar'):
            if not (img_file and secret_msg and key):
                st.error('Lengkapi semua field (gambar, pesan, dan kunci)')
                st.stop()
            try:
                img = Image.open(img_file).convert('RGB')
                payload = secret_msg.encode('utf-8')

                # XOR encryption menggunakan key
                key_bytes = key.encode('utf-8')
                encrypted_payload = bytes([b ^ key_bytes[i % len(key_bytes)] for i, b in enumerate(payload)])
                
                header = b'STG1' + len(encrypted_payload).to_bytes(4,'big')  # STG1 = format baru pakai key
                data = header + encrypted_payload
                bits = [(byte >> i) & 1 for byte in data for i in range(7,-1,-1)]

                arr = np.array(img)
                flat = arr.flatten().astype(np.uint8)
                if len(bits) > flat.size:
                    st.error('Pesan terlalu besar untuk gambar ini'); st.stop()

                # LSB Matching
                for i, b in enumerate(bits):
                    if (flat[i] & 1) != b:  
                        flat[i] = flat[i] + 1 if flat[i] < 255 else flat[i] - 1

                new_img = flat.reshape(arr.shape).astype(np.uint8)
                out = Image.fromarray(new_img)
                buf = io.BytesIO(); out.save(buf, format='PNG')
                st.image(out)
                st.download_button('Download Stego Image', buf.getvalue(), file_name='stego_encrypted.png', mime='image/png')

                st.success('Pesan disisipkan dengan kunci. Simpan kunci baik-baik, dibutuhkan saat ekstraksi.')
            except Exception as e:
                st.error(f'Error: {e}')

    with tab2:
        stego = st.file_uploader('Upload stego PNG', type=['png'], key='extract')
        key = st.text_input('Masukkan Kunci Stegano', type='password')
        
        if st.button('Extract'):
            if not (stego and key):
                st.error('Upload file dan masukkan kunci!')
                st.stop()
            try:
                img = Image.open(stego).convert('RGB')
                arr = np.array(img)
                flat = arr.flatten().astype(np.uint8)

                header_bits = [flat[i] & 1 for i in range(64)]
                header = bytes(int(''.join(str(bit) for bit in header_bits[i:i+8]),2) for i in range(0,64,8))
                if not header.startswith(b'STG0') and not header.startswith(b'STG1'):
                    st.error('No valid payload'); st.stop()

                length = int.from_bytes(header[4:8],'big')
                total_bits = (8 + length) * 8
                bits = [flat[i] & 1 for i in range(total_bits)]
                data = bytes(int(''.join(str(bit) for bit in bits[i:i+8]),2) for i in range(0,total_bits,8))
                payload = data[8:]

                # XOR decryption
                key_bytes = key.encode('utf-8')
                decrypted_payload = bytes([b ^ key_bytes[i % len(key_bytes)] for i, b in enumerate(payload)])

                st.text_area('Extracted message', decrypted_payload.decode('utf-8', errors='replace'))
                st.success('Extract success (dengan kunci yang benar)')
            except Exception as e:
                st.error(f'Failed extract: {e}')


# File encryption (AES-128-CBC)
elif menu == 'Enkripsi File':
    st.title('File Encryption (AES-128-CBC)')
    tab1, tab2 = st.tabs(['Encrypt File','Decrypt File'])
    with tab1:
        uploaded = st.file_uploader('Pilih file', key='file_enc')
        fernet_key = st.text_input('Fernet Key untuk file', type='password')
        if st.button('Encrypt & Download'):
            if not (uploaded and fernet_key): st.error('File & Fernet Key diperlukan'); st.stop()
            try:
                data = uploaded.read()
                encrypted = encrypt_file_aes128(data, fernet_key)
                st.download_button('Download Encrypted', encrypted, file_name=uploaded.name + '.enc', mime='application/octet-stream')
                # record file metadata
                try:
                    conn = get_connection(); cur = conn.cursor()
                    cur.execute('INSERT INTO files (file_name, encrypted) VALUES (%s,%s)', (uploaded.name,1))
                    file_id = cur.lastrowid
                    cur.execute('INSERT INTO transfer_logs (agent_id, aksi, algoritma, file_id, keterangan_encrypted) VALUES (%s,%s,%s,%s,%s)', (st.session_state.user_id,'enkripsi','AES-128-CBC',file_id,None))
                    conn.commit(); cur.close(); conn.close()
                except Exception:
                    pass
                st.success('File terenkripsi (download tersedia).')
            except Exception as e:
                st.error(f'Gagal enkripsi file: {e}')
    with tab2:
        uploaded = st.file_uploader('Pilih file .enc untuk dekripsi', key='file_dec')
        fernet_key = st.text_input('Fernet Key untuk dekripsi file', type='password', key='file_dec_pass')
        if st.button('Decrypt File'):
            if not (uploaded and fernet_key):
                st.error('File & Fernet Key diperlukan')
                st.stop()
            try:
                data = uploaded.read()
                decrypted = decrypt_file_aes128(data, fernet_key)

                original_name = uploaded.name.replace('.enc', '')
                name_parts = original_name.split('.')
                if len(name_parts) > 1:
                    ext = name_parts[-1].lower()
                else:
                    ext = ''  
                out_name = f"{'.'.join(name_parts[:-1])}_decrypted.{ext}" if ext else f"{original_name}_decrypted"

                mime_map = {
                    'pdf': 'application/pdf',
                    'txt': 'text/plain',
                    'docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
                    'jpg': 'image/jpeg',
                    'jpeg': 'image/jpeg',
                    'png': 'image/png',
                    'csv': 'text/csv',
                    'json': 'application/json'
                }
                mime_type = mime_map.get(ext, 'application/octet-stream')

                buf = io.BytesIO(decrypted)
                st.download_button(
                    'Download Decrypted',
                    buf,
                    file_name=out_name,
                    mime=mime_type
                )
                st.success(f'File berhasil didekripsi ({ext.upper() if ext else "UNKNOWN"})')
            except Exception as e:
                st.error(f'Gagal dekripsi file: {e}')



# Transfer Logs (list + decrypt option)
elif menu == 'Transfer Logs':
    st.title('Transfer Logs')
    try:
        conn = get_connection(); cur = conn.cursor(dictionary=True)
        if st.session_state.role == 'admin':
            cur.execute('SELECT t.id, t.agent_id, t.receiver_id, t.aksi, t.algoritma, t.pemain_encrypted, t.klub_tujuan_encrypted, t.harga_encrypted, t.keterangan_encrypted, t.decrypt_code_hash, t.waktu, a.username FROM transfer_logs t LEFT JOIN agents a ON t.agent_id=a.id ORDER BY t.id ASC LIMIT 500')
        else:
            cur.execute('SELECT t.id, t.agent_id, t.receiver_id, t.aksi, t.algoritma, t.pemain_encrypted, t.klub_tujuan_encrypted, t.harga_encrypted, t.keterangan_encrypted, t.decrypt_code_hash, t.waktu, a.username FROM transfer_logs t LEFT JOIN agents a ON t.agent_id=a.id WHERE (t.agent_id=%s OR t.receiver_id=%s) ORDER BY t.id ASC LIMIT 500', (st.session_state.user_id, st.session_state.user_id))
        rows = cur.fetchall(); cur.close(); conn.close()
    except Exception as e:
        st.error(f'Gagal ambil logs: {e}'); rows = []
    if not rows: st.info('Belum ada logs')
    else:
        preview = []
        for r in rows:
            preview.append({'id': r['id'], 'agent': r.get('username'), 'receiver': r.get('receiver_id'), 'aksi': r['aksi'], 'algoritma': r['algoritma'], 'pemain_preview': (r['pemain_encrypted'][:50]+'...') if r.get('pemain_encrypted') else '', 'waktu': r['waktu']})
        st.table(preview)
        st.info('Untuk dekripsi: Gunakan menu "Secure Transfer -> Dekripsi" dan paste KODE dekripsi (wajib).')