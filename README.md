# NetCloud Music

Pemutar musik **Navidrome** untuk Android, dan siap dikembangkan untuk iOS.
Satu codebase Flutter membungkus tampilan web di `assets/web/index.html`,
jadi UI yang sama persis dipakai di kedua platform.

## 📱 Download APK Android

Cara paling gampang: buka tab **Releases** di repository ini, download
**`NetCloud-Music.apk`** dari rilis terbaru, lalu install di HP Android.

Kalau muncul peringatan *"install dari sumber tidak dikenal"*, izinkan
untuk browser atau file manager yang kamu pakai — itu normal untuk APK
di luar Play Store.

> APK saat ini ditandatangani dengan *debug key*: cukup untuk install
> manual (sideload). Untuk Play Store nanti perlu *release keystore*
> sendiri — jangan commit file `*.jks`/`key.properties` ke repo.

## 📱 iPhone / iOS (PWA)

Versi web/PWA ada di folder `docs/` dan diterbitkan lewat **GitHub Pages**:

1. Di repo ini buka **Settings → Pages**.
2. *Build and deployment*: pilih **Deploy from a branch**, branch **`main`**,
   folder **`/docs`**, lalu **Save**.
3. Tunggu ±1 menit, buka **https://sucifery.github.io/netcloud-music/**
   di **Safari** iPhone.
4. Ketuk tombol **Share** → **Add to Home Screen** → **Add**.

Ikon NetCloud Music akan muncul di Home Screen dan terbuka layar penuh
seperti aplikasi, lengkap dengan cache offline (service worker).

> Untuk aplikasi iOS asli (.ipa/TestFlight) tetap perlu akun Apple
> Developer untuk code signing — lihat bagian iOS di bawah.

## 🔨 Cara build otomatis (GitHub Actions)

Tidak perlu install Flutter di komputer. Setiap push ke `main`:

1. Workflow **Build Android APK** jalan otomatis.
2. Hasilnya bisa didownload dari tab **Actions** → run terbaru →
   artifact **`NetCloud-Music-APK`** (tersimpan 90 hari).

Setiap push ke `main` juga memperbarui rilis **`latest`** di tab
**Releases**, jadi APK terbaru selalu bisa didownload dari sana.
Untuk rilis berversi, salah satu:

- Push tag versi, contoh: `git tag v1.0.0 && git push origin v1.0.0`, atau
- Tab **Actions** → **Build Android APK** → **Run workflow** →
  centang *publish_release* dan isi tag-nya (mis. `v1.0.1`).

## 🍎 iOS (nanti)

Struktur proyek sudah siap iOS: folder `ios/` dibuat otomatis oleh
workflow yang sama (`flutter create --platforms=android,ios`), dan
`tool/patch_ios.py` mengatur nama aplikasi + izin server HTTP.

Workflow **Build iOS (unsigned)** (Actions → Run workflow) membuktikan
build iOS jalan dan menghasilkan `Runner.app` tanpa tanda tangan.

Untuk file `.ipa` yang bisa diinstall di iPhone sungguhan, Apple
mewajibkan *code signing* dengan akun **Apple Developer** (atau
TestFlight). Setelah punya akunnya, tambahkan sertifikat + provisioning
profile sebagai GitHub Secrets lalu ganti perintah build menjadi
`flutter build ipa`.

## 🗂️ Struktur proyek

```
├── assets/web/index.html        # seluruh UI aplikasi (satu file)
├── lib/main.dart                # pembungkus Flutter (WebView)
├── tool/
│   ├── patch_android.py         # label, izin internet, HTTP Navidrome
│   └── patch_ios.py             # nama aplikasi, izin HTTP iOS
└── .github/workflows/
    ├── build-android.yml        # build APK + publish ke Releases
    └── build-ios.yml            # build iOS unsigned (manual)
```

Folder `android/` dan `ios/` sengaja tidak di-commit — keduanya dibuat
otomatis saat build, supaya repo tetap kecil dan bersih. Kalau nanti
perlu kode native khusus (mis. ikon aplikasi, notifikasi pemutaran),
hapus baris `android/`/`ios/` dari `.gitignore` lalu commit foldernya.

## ▶️ Build lokal (opsional)

```bash
flutter create --platforms=android,ios --org com.netcloud --project-name netcloud_music .
python3 tool/patch_android.py
python3 tool/patch_ios.py
flutter pub get
flutter build apk --release   # Android
flutter build ios --release   # iOS (perlu Mac + Xcode)
```

## ✨ Fitur UI saat ini

- 19 tema (tanpa tema pink) + 7 background anime lucu yang tertanam
  langsung di file, jadi gambar tidak pernah kosong
- Tanpa peran admin/member — semua pengguna bisa buat album,
  tambah/hapus lagu, dan hapus album
- Bahasa Inggris & Bahasa Indonesia
- Equalizer, lirik tersinkron, sleep timer, unduhan offline (demo)
