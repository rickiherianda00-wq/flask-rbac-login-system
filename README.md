# P-13 Flask Login — Versi Pengembangan Lanjutan

Sistem login & RBAC (Role-Based Access Control) dengan arsitektur modular,
database asli, dan fitur keamanan dasar yang biasa ada di sistem production.

## Cara menjalankan

```bash
# 1. (Opsional tapi disarankan) buat virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # Mac/Linux

# 2. Install dependency
pip install -r requirements.txt

# 3. Jalankan
python app.py
```

Buka `http://127.0.0.1:5000`. Database SQLite (`instance/app.db`) akan
**dibuat otomatis** saat pertama kali dijalankan, lengkap dengan 3 akun demo:

| Username | Password   | Role   |
|----------|------------|--------|
| admin    | admin123   | admin  |
| editor   | editor123  | editor |
| user     | user123    | user   |

Kalau mau mulai dari database kosong lagi, tinggal hapus file `instance/app.db`.

## Apa yang berubah dari versi sebelumnya

**Penyimpanan data**
Dulu pakai dictionary hardcode di `app.py` (hilang tiap restart server).
Sekarang pakai SQLite + SQLAlchemy — data user, riwayat login, dan audit log
benar-benar tersimpan permanen.

**Keamanan**
- Password di-hash (`werkzeug.security`), tidak lagi plain text.
- Rate limiting di endpoint login (`Flask-Limiter`) — maksimal 10 percobaan/menit per IP.
- Account lockout otomatis: 5x gagal login berturut-turut → akun terkunci 5 menit.
- Session idle timeout: otomatis logout setelah 30 menit tidak aktif.
- Admin tidak bisa menurunkan role atau men-suspend akunnya sendiri (mencegah lockout diri sendiri).

**Fitur baru**
- Dashboard menampilkan riwayat login asli (waktu + IP), bukan data statis.
- Panel admin: pencarian user, filter by role, pagination, ubah role langsung dari tabel,
  suspend/aktifkan akun, dengan modal konfirmasi (bukan `alert()` browser).
- Audit log (`/admin/audit-log`): jejak setiap aksi penting (login, logout, register,
  ganti role, suspend/aktivasi) — siapa melakukan apa dan kapan.
- Dark mode toggle (tersimpan di localStorage browser).

**Struktur kode**
`app.py` yang dulunya 229 baris dalam satu file sekarang dipecah jadi modul:

```
app.py              → application factory, seed database, session timeout
config.py           → semua konfigurasi terpusat
extensions.py       → inisialisasi db, login_manager, limiter
models.py           → User, LoginHistory, AuditLog
utils/decorators.py → role_required (RBAC)
routes/
  auth.py           → login, register, logout
  dashboard.py       → dashboard
  admin.py            → panel admin & audit log
  content.py           → editor page
```

## Catatan untuk pengembangan lebih lanjut

- `SECRET_KEY` di `config.py` masih nilai demo — ganti dengan environment
  variable asli kalau pernah dideploy ke server publik.
- Flask-Limiter akan menampilkan warning "in-memory storage is not recommended
  for production" saat dijalankan — itu normal untuk mode development. Di
  production, biasanya storage diarahkan ke Redis.
- Untuk menambah role baru, cukup ubah `ROLE_CHOICES` di `models.py` dan
  tambahkan class CSS `.role-{nama}` di `static/css/style.css`.
