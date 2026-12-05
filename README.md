# SetLab — Set Calculator

Aplikasi kalkulator himpunan berbasis web yang dibuat dari program Python Tkinter menggunakan HTML, CSS, dan JavaScript murni.

## Cara menjalankan

1. Ekstrak folder `set-calculator-web`.
2. Buka file `index.html` menggunakan browser (Chrome, Edge, Firefox, dan sejenisnya).
3. Masukkan anggota himpunan A, B, dan semesta U dengan pemisah koma.
4. Pilih operasi yang ingin dihitung.

Aplikasi berjalan langsung di browser dan tidak memerlukan instalasi, server, database, atau koneksi internet. Koneksi internet hanya diperlukan untuk memuat font Manrope dan DM Mono; jika tidak tersedia, aplikasi menggunakan font pengganti dari sistem.

## Fitur

- Gabungan (A ∪ B)
- Irisan (A ∩ B)
- Selisih (A − B dan B − A)
- Selisih simetris (A △ B)
- Komplemen A dan B
- Validasi bilangan bulat dan keanggotaan A/B di dalam U
- Duplikat otomatis dihilangkan karena data diolah sebagai himpunan
- Diagram Venn dan anggota semesta di luar A ∪ B
- Tombol isi contoh dan reset
- Tampilan responsif untuk desktop dan ponsel

## Struktur file

- `index.html` — struktur dan komponen halaman.
- `style.css` — warna, layout, tipografi, dan responsivitas.
- `script.js` — parsing input, operasi himpunan, validasi, dan diagram Venn.
