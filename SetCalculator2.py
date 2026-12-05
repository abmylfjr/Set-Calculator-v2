"""Set Calculator + Diagram Venn
Proyek Matematika Diskrit | Python 3 + Tkinter (tanpa library tambahan)

Jalankan aplikasi : python set_calculator_venn.py
Jalankan pengujian: python set_calculator_venn.py --uji

Format input yang diterima: 1,2,3 | 1 2 3 | {1; 2; 3} | a,b,c | {} | ∅
Anggota himpunan berupa bilangan bulat atau kata tanpa spasi.
"""

from __future__ import annotations

import math
import re
import sys
import tkinter as tk
from tkinter import ttk


# ============================================================================
# 1. LOGIKA MATEMATIKA DISKRIT (terpisah dari GUI)
# ============================================================================

SIMBOL_KOSONG = "∅"
MAKS_PANJANG_TOKEN = 30
MAKS_PANJANG_INPUT = 50_000
MAKS_ANGGOTA = 5_000
MAKS_TAMPIL = 250


class InputError(ValueError):
    """Kesalahan input; kolom berisi nama input yang perlu diperbaiki."""

    def __init__(self, pesan: str, kolom: tuple[str, ...] = ()) -> None:
        super().__init__(pesan)
        self.kolom = tuple(kolom)


# Nomor wilayah diagram:
# 0 = bagian U di luar A dan B, 1 = hanya A, 2 = hanya B, 3 = A irisan B.
OPERASI = {
    "Union": {
        "label": "Gabungan",
        "simbol": "A ∪ B",
        "dipakai": "AB",
        "wilayah": (1, 2, 3),
        "deskripsi": "Menggabungkan semua anggota A dan B tanpa mengulang anggota yang sama.",
    },
    "Intersection": {
        "label": "Irisan",
        "simbol": "A ∩ B",
        "dipakai": "AB",
        "wilayah": (3,),
        "deskripsi": "Mengambil anggota yang terdapat di A sekaligus di B.",
    },
    "A - B": {
        "label": "Selisih A − B",
        "simbol": "A − B",
        "dipakai": "AB",
        "wilayah": (1,),
        "deskripsi": "Mengambil anggota A yang tidak terdapat di B.",
    },
    "B - A": {
        "label": "Selisih B − A",
        "simbol": "B − A",
        "dipakai": "AB",
        "wilayah": (2,),
        "deskripsi": "Mengambil anggota B yang tidak terdapat di A.",
    },
    "Symmetric Difference": {
        "label": "Beda Setangkup",
        "simbol": "A △ B",
        "dipakai": "AB",
        "wilayah": (1, 2),
        "deskripsi": "Mengambil anggota yang hanya ada di salah satu himpunan, bukan di keduanya.",
    },
    "Complement A": {
        "label": "Komplemen A",
        "simbol": "Aᶜ = U − A",
        "dipakai": "AU",
        "wilayah": (0, 2),
        "deskripsi": "Mengambil semua anggota semesta U yang tidak termasuk dalam A.",
    },
    "Complement B": {
        "label": "Komplemen B",
        "simbol": "Bᶜ = U − B",
        "dipakai": "BU",
        "wilayah": (0, 1),
        "deskripsi": "Mengambil semua anggota semesta U yang tidak termasuk dalam B.",
    },
}

FUNGSI_OPERASI = {
    "Union": lambda s: s["A"] | s["B"],
    "Intersection": lambda s: s["A"] & s["B"],
    "A - B": lambda s: s["A"] - s["B"],
    "B - A": lambda s: s["B"] - s["A"],
    "Symmetric Difference": lambda s: s["A"] ^ s["B"],
    "Complement A": lambda s: s["U"] - s["A"],
    "Complement B": lambda s: s["U"] - s["B"],
}


def ke_elemen(token: str):
    """Ubah token menjadi integer atau kata; None jika formatnya tidak valid."""
    if len(token) > MAKS_PANJANG_TOKEN:
        return None
    if re.fullmatch(r"[+-]?[0-9]+", token):
        return int(token)
    # Diawali huruf; setelahnya boleh huruf, angka, atau garis bawah.
    if re.fullmatch(r"[^\W\d_]\w*", token, flags=re.UNICODE):
        return token
    return None


def baca_himpunan(teks: str, nama: str) -> set:
    """Parse teks menjadi set. Pemisah: koma, titik koma, atau spasi."""
    if not isinstance(teks, str):
        raise InputError(f"Input himpunan {nama} harus berupa teks.", (nama,))

    if len(teks) > MAKS_PANJANG_INPUT:
        raise InputError(
            f"Input {nama} terlalu panjang. Batasnya {MAKS_PANJANG_INPUT:,} karakter.",
            (nama,),
        )

    isi = teks.strip()
    if not isi:
        raise InputError(
            f"Himpunan {nama} belum diisi. Untuk himpunan kosong, tulis {{}} atau {SIMBOL_KOSONG}.",
            (nama,),
        )

    # Kurung kurawal harus berpasangan dan hanya boleh membungkus seluruh isi.
    buka, tutup = isi.startswith("{"), isi.endswith("}")
    if buka != tutup or isi.count("{") != int(buka) or isi.count("}") != int(tutup):
        raise InputError(
            f"Penulisan himpunan {nama} tidak tepat. Gunakan kurung kurawal yang berpasangan, misalnya {{1, 2, 3}}.",
            (nama,),
        )
    if buka and tutup:
        isi = isi[1:-1].strip()

    if isi in ("", SIMBOL_KOSONG):
        return set()

    token_list = [t for t in re.split(r"[,;\s]+", isi) if t]
    if len(token_list) > MAKS_ANGGOTA * 2:
        raise InputError(
            f"Himpunan {nama} memuat terlalu banyak token. Batas input adalah {MAKS_ANGGOTA:,} anggota unik.",
            (nama,),
        )

    hasil = set()
    salah = []
    for token in token_list:
        elemen = ke_elemen(token)
        if elemen is None:
            salah.append(token)
        else:
            hasil.add(elemen)
            if len(hasil) > MAKS_ANGGOTA:
                raise InputError(
                    f"Himpunan {nama} melebihi batas {MAKS_ANGGOTA:,} anggota unik.",
                    (nama,),
                )

    if salah:
        contoh = ", ".join(repr(t[:18]) for t in salah[:3])
        if len(salah) > 3:
            contoh += ", ..."
        raise InputError(
            f"Himpunan {nama} memuat anggota tidak valid: {contoh}.\n"
            "Gunakan bilangan bulat atau kata tanpa spasi, dipisahkan koma atau spasi.",
            (nama,),
        )

    return hasil


def kunci_urut(elemen):
    """Urutkan bilangan secara numerik, lalu kata secara alfabetis."""
    if isinstance(elemen, int):
        return (0, elemen, "", "")
    return (1, 0, str(elemen).casefold(), str(elemen))


def format_himpunan(himpunan: set, maks: int | None = None) -> str:
    """Format set ke notasi matematika; maks membatasi anggota yang ditampilkan."""
    if not himpunan:
        return SIMBOL_KOSONG

    urut = sorted(himpunan, key=kunci_urut)
    if maks is not None and len(urut) > maks:
        sisa = len(urut) - maks
        anggota = ", ".join(map(str, urut[:maks]))
        return "{" + anggota + f", … (+{sisa:,} anggota)" + "}"
    return "{" + ", ".join(map(str, urut)) + "}"


def ringkas(himpunan: set, maks: int = 5) -> str:
    """Format ringkas untuk label di dalam diagram."""
    if not himpunan:
        return SIMBOL_KOSONG
    urut = sorted(himpunan, key=kunci_urut)
    teks = ", ".join(map(str, urut[:maks]))
    return teks + (", …" if len(urut) > maks else "")


def wilayah_elemen(A: set, B: set, U: set | None = None) -> dict[int, set]:
    """Pisahkan anggota ke dalam empat wilayah diagram Venn."""
    wilayah = {
        1: A - B,
        2: B - A,
        3: A & B,
    }
    if U is not None:
        wilayah[0] = U - (A | B)
    return wilayah


def siapkan_data(nama: str, teks: dict[str, str]) -> dict[str, set]:
    """Baca dan validasi hanya himpunan yang diperlukan oleh operasi terpilih."""
    if nama not in OPERASI:
        raise ValueError(f"Operasi tidak dikenal: {nama}")

    dipakai = OPERASI[nama]["dipakai"]
    data = {k: baca_himpunan(teks.get(k, ""), k) for k in dipakai}

    # Untuk operasi biasa, U bersifat opsional. Jika diisi, validasi juga isinya.
    if "U" not in data and teks.get("U", "").strip():
        data["U"] = baca_himpunan(teks["U"], "U")

    if "U" in data:
        for k in dipakai.replace("U", ""):
            di_luar = data[k] - data["U"]
            if di_luar:
                raise InputError(
                    f"Himpunan {k} memiliki anggota di luar semesta U: {format_himpunan(di_luar, 15)}.\n"
                    f"Tambahkan anggota tersebut ke U atau hapus dari {k}.",
                    (k, "U"),
                )

    return data


def hitung_operasi(nama: str, teks: dict[str, str]) -> set:
    """Fungsi utama perhitungan; dapat digunakan tanpa membuka GUI."""
    data = siapkan_data(nama, teks)
    return FUNGSI_OPERASI[nama](data)


def uji() -> None:
    """Pengujian otomatis logika, validasi, dan konsistensi arsiran diagram."""
    contoh = {
        "A": "1,2,3,4,5",
        "B": "4 5 6 7 8",
        "U": "1,2,3,4,5,6,7,8,9",
    }
    harapan = {
        "Union": "{1, 2, 3, 4, 5, 6, 7, 8}",
        "Intersection": "{4, 5}",
        "A - B": "{1, 2, 3}",
        "B - A": "{6, 7, 8}",
        "Symmetric Difference": "{1, 2, 3, 6, 7, 8}",
        "Complement A": "{6, 7, 8, 9}",
        "Complement B": "{1, 2, 3, 9}",
    }
    for nama, hasil_teks in harapan.items():
        aktual = format_himpunan(hitung_operasi(nama, contoh))
        assert aktual == hasil_teks, (nama, aktual, hasil_teks)

    assert baca_himpunan("1,2,3,", "A") == {1, 2, 3}
    assert baca_himpunan("{1; 2 3}", "A") == {1, 2, 3}
    assert baca_himpunan("{}", "A") == set()
    assert baca_himpunan("∅", "A") == set()
    assert format_himpunan(baca_himpunan("b a 10 2 -1", "A")) == "{-1, 2, 10, a, b}"
    assert hitung_operasi("Union", {"A": "1", "B": "2"}) == {1, 2}
    # Kolom B tidak dibutuhkan untuk komplemen A dan memang tidak divalidasi.
    assert hitung_operasi("Complement A", {"A": "1", "B": "!!!", "U": "1,2"}) == {2}

    def harus_error(fungsi, *args):
        try:
            fungsi(*args)
        except InputError as error:
            return error
        raise AssertionError(f"Seharusnya terjadi InputError: {args}")

    for salah in ("", "  ", "1,2x", "{1,2", "1,2}", "3.5", "{1,{2}}"):
        harus_error(baca_himpunan, salah, "A")

    error = harus_error(hitung_operasi, "Complement A", {"A": "1,9", "U": "1,2"})
    assert error.kolom == ("A", "U")
    error = harus_error(hitung_operasi, "Complement B", {"B": "1", "U": ""})
    assert error.kolom == ("U",)
    error = harus_error(hitung_operasi, "Union", {"A": "1,2", "B": "2,3", "U": "1,2"})
    assert error.kolom == ("B", "U")

    data = {"A": {1, 2, 3, 4, 5}, "B": {4, 5, 6, 7, 8}, "U": set(range(1, 10))}
    wilayah = wilayah_elemen(data["A"], data["B"], data["U"])
    for nama, operasi in OPERASI.items():
        gabungan_wilayah = set().union(*(wilayah[i] for i in operasi["wilayah"]))
        assert FUNGSI_OPERASI[nama](data) == gabungan_wilayah, nama

    assert ringkas(set()) == SIMBOL_KOSONG
    assert ringkas(set(range(20))) == "0, 1, 2, 3, 4, …"
    assert format_himpunan(set(range(500)), 10).endswith("(+490 anggota)}")
    print("Semua pengujian lulus.")


# ============================================================================
# 2. TAMPILAN TKINTER
# ============================================================================

# Palet warna: gelap, dengan aksen biru, ungu, dan hijau.
BG = "#111522"
PANEL = "#1B2233"
PANEL_2 = "#232D42"
BORDER = "#303C54"
TEXT = "#E8EEF8"
MUTED = "#9AAAC2"
BLUE = "#78A9FF"
PURPLE = "#B69CFF"
GREEN = "#72E0B5"
GREEN_DARK = "#163D37"
RED = "#FF8295"
WHITE = "#FFFFFF"

# Warna dasar per wilayah saat tidak dipilih.
WARNA_WILAYAH = {
    0: "#263044",  # di luar kedua himpunan, tetapi masih di dalam U
    1: "#263F5A",  # hanya A
    2: "#41365D",  # hanya B
    3: "#28534F",  # irisan
}

NAMA_KOLOM = {
    "A": ("HIMPUNAN A", "Contoh: 1, 2, 3, 4"),
    "B": ("HIMPUNAN B", "Contoh: 3, 4, 5, 6"),
    "U": ("SEMESTA U", "Opsional untuk operasi biasa; wajib untuk komplemen"),
}


class Aplikasi:
    """Antarmuka aplikasi kalkulator himpunan."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Set Theory Studio | Set Calculator")
        self.root.configure(bg=BG)
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        lebar_awal = min(1220, max(1000, screen_w - 60))
        tinggi_awal = min(860, max(680, screen_h - 70))
        self.root.minsize(min(1000, lebar_awal), min(680, tinggi_awal))
        self.root.geometry(f"{lebar_awal}x{tinggi_awal}")

        self.entri: dict[str, tk.Entry] = {}
        self.var: dict[str, tk.StringVar] = {}
        self.tombol_operasi: dict[str, tk.Button] = {}
        self.operasi_terakhir = "Union"
        self.hasil_terakhir: set | None = None
        self.teks_salin = ""
        self._timer_salin = None

        self._atur_gaya_ttk()
        self._bangun_tampilan()
        self._atur_shortcut()
        self._atur_posisi_jendela()
        self.entri["A"].focus_set()
        self._render_diagram(None, None)
        self._tandai_operasi("Union")
        self._tulis_hasil([("Hasil perhitungan akan muncul di sini.\n", "info")])
        self._set_status("Siap. Isi himpunan A dan B, lalu pilih operasi.")

    # ------------------------------------------------------------------
    # Komponen dan gaya
    # ------------------------------------------------------------------

    def _atur_gaya_ttk(self) -> None:
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure(
            "Vertical.TScrollbar",
            background=PANEL_2,
            troughcolor=PANEL,
            bordercolor=PANEL,
            arrowcolor=TEXT,
            lightcolor=PANEL_2,
            darkcolor=PANEL_2,
        )

    def _atur_posisi_jendela(self) -> None:
        self.root.update_idletasks()
        lebar = self.root.winfo_width()
        tinggi = self.root.winfo_height()
        x = max(0, (self.root.winfo_screenwidth() - lebar) // 2)
        y = max(0, (self.root.winfo_screenheight() - tinggi) // 2)
        self.root.geometry(f"{lebar}x{tinggi}+{x}+{y}")

    def _card(self, induk, padding: int = 14) -> tk.Frame:
        return tk.Frame(
            induk,
            bg=PANEL,
            padx=padding,
            pady=padding,
            highlightthickness=1,
            highlightbackground=BORDER,
            highlightcolor=BORDER,
        )

    def _judul_card(self, induk, judul: str, keterangan: str | None = None) -> None:
        tk.Label(
            induk, text=judul, bg=PANEL, fg=TEXT,
            font=("Segoe UI", 10, "bold"), anchor="w",
        ).pack(fill="x")
        if keterangan:
            tk.Label(
                induk, text=keterangan, bg=PANEL, fg=MUTED,
                font=("Segoe UI", 8), anchor="w", justify="left",
            ).pack(fill="x", pady=(3, 8))

    def _buat_tombol(self, induk, teks: str, perintah, *, warna=PANEL_2, fg=TEXT,
                     lebar=None, tebal=False) -> tk.Button:
        opsi = {
            "text": teks,
            "command": perintah,
            "bg": warna,
            "fg": fg,
            "activebackground": BLUE,
            "activeforeground": BG,
            "relief": "flat",
            "bd": 0,
            "highlightthickness": 0,
            "cursor": "hand2",
            "font": ("Segoe UI", 9, "bold" if tebal else "normal"),
            "pady": 8,
        }
        if lebar is not None:
            opsi["width"] = lebar
        tombol = tk.Button(induk, **opsi)

        # Efek hover sederhana tanpa library eksternal.
        warna_awal = warna
        tombol.bind("<Enter>", lambda _e: tombol.configure(bg="#35445F"))
        tombol.bind("<Leave>", lambda _e: tombol.configure(bg=warna_awal))
        return tombol

    # ------------------------------------------------------------------
    # Susunan halaman
    # ------------------------------------------------------------------

    def _bangun_tampilan(self) -> None:
        wadah = tk.Frame(self.root, bg=BG, padx=22, pady=16)
        wadah.pack(fill="both", expand=True)
        wadah.grid_columnconfigure(0, weight=5, uniform="kolom")
        wadah.grid_columnconfigure(1, weight=6, uniform="kolom")
        wadah.grid_rowconfigure(1, weight=1)

        self._bangun_header(wadah)

        kiri = tk.Frame(wadah, bg=BG)
        kanan = tk.Frame(wadah, bg=BG)
        kiri.grid(row=1, column=0, sticky="nsew", padx=(0, 9), pady=(14, 0))
        kanan.grid(row=1, column=1, sticky="nsew", padx=(9, 0), pady=(14, 0))
        kiri.grid_columnconfigure(0, weight=1)
        kanan.grid_columnconfigure(0, weight=1)
        kanan.grid_rowconfigure(0, weight=4)
        kanan.grid_rowconfigure(1, weight=3)

        self._bangun_input(kiri)
        self._bangun_operasi(kiri)
        self._bangun_diagram(kanan)
        self._bangun_hasil(kanan)
        self._bangun_footer(wadah)

    def _bangun_header(self, induk) -> None:
        header = tk.Frame(induk, bg=BG)
        header.grid(row=0, column=0, columnspan=2, sticky="ew")
        header.grid_columnconfigure(0, weight=1)

        tk.Label(
            header, text="SET THEORY STUDIO", bg=BG, fg=GREEN,
            font=("Segoe UI", 9, "bold"), anchor="w",
        ).grid(row=0, column=0, sticky="w")
        tk.Label(
            header, text="Kalkulator Himpunan", bg=BG, fg=TEXT,
            font=("Segoe UI", 24, "bold"), anchor="w",
        ).grid(row=1, column=0, sticky="w", pady=(2, 0))
        tk.Label(
            header,
            text="Visualisasikan operasi himpunan melalui perhitungan dan diagram Venn.",
            bg=BG, fg=MUTED, font=("Segoe UI", 9), anchor="w",
        ).grid(row=2, column=0, sticky="w", pady=(2, 0))

        tk.Label(
            header, text="MATEMATIKA DISKRIT  •  PYTHON",
            bg=PANEL_2, fg=BLUE, padx=12, pady=7,
            font=("Segoe UI", 8, "bold"),
        ).grid(row=1, column=1, rowspan=2, sticky="e", padx=(12, 0))

    def _bangun_input(self, induk) -> None:
        card = self._card(induk, 13)
        card.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        self._judul_card(card, "01  ·  INPUT HIMPUNAN", "Pisahkan anggota dengan koma, titik koma, atau spasi.")

        for nama in ("A", "B", "U"):
            baris = tk.Frame(card, bg=PANEL)
            baris.pack(fill="x", pady=(3, 5))
            label_frame = tk.Frame(baris, bg=PANEL)
            label_frame.pack(fill="x", pady=(0, 4))
            judul, petunjuk = NAMA_KOLOM[nama]
            tk.Label(
                label_frame, text=judul, bg=PANEL, fg=TEXT,
                font=("Segoe UI", 8, "bold"),
            ).pack(side="left")
            tk.Label(
                label_frame, text=petunjuk, bg=PANEL, fg=MUTED,
                font=("Segoe UI", 7),
            ).pack(side="right")

            variabel = tk.StringVar()
            entri = tk.Entry(
                baris, textvariable=variabel, bg="#111827", fg=TEXT,
                insertbackground=GREEN, selectbackground=BLUE,
                selectforeground=BG, relief="flat", bd=0,
                font=("Consolas", 10),
                highlightthickness=1, highlightbackground=BORDER,
                highlightcolor=BLUE,
            )
            entri.pack(fill="x", ipady=7)
            variabel.trace_add("write", lambda *_args, widget=entri: widget.configure(bg="#111827"))
            self.var[nama] = variabel
            self.entri[nama] = entri

        aksi = tk.Frame(card, bg=PANEL)
        aksi.pack(fill="x", pady=(7, 0))
        self._buat_tombol(aksi, "ISI CONTOH", self.isi_contoh, warna="#29413F", fg=GREEN).pack(side="left")
        self._buat_tombol(aksi, "BERSIHKAN", self.reset, warna=PANEL_2, fg=TEXT).pack(side="right")

    def _bangun_operasi(self, induk) -> None:
        card = self._card(induk, 13)
        card.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        self._judul_card(card, "02  ·  PILIH OPERASI", "Klik salah satu operasi untuk menghitung dan memperbarui diagram.")

        grid = tk.Frame(card, bg=PANEL)
        grid.pack(fill="x")
        grid.grid_columnconfigure(0, weight=1, uniform="ops")
        grid.grid_columnconfigure(1, weight=1, uniform="ops")

        for index, (nama, detail) in enumerate(OPERASI.items()):
            teks = f"{detail['label']}   {detail['simbol']}"
            tombol = self._buat_tombol(
                grid, teks, lambda key=nama: self.hitung(key),
                warna=PANEL_2, fg=TEXT, tebal=False,
            )
            tombol.grid(row=index // 2, column=index % 2, sticky="ew", padx=3, pady=3)
            self.tombol_operasi[nama] = tombol

    def _bangun_hasil(self, induk) -> None:
        card = self._card(induk, 13)
        card.grid(row=1, column=0, sticky="nsew", pady=(10, 0))
        self._judul_card(card, "03  ·  HASIL PERHITUNGAN", "Hasil ditampilkan dalam notasi himpunan.")

        self.metrik = tk.Frame(card, bg=PANEL)
        self.metrik.pack(fill="x", pady=(0, 8))
        self.label_metrik = {}
        for nama in ("A", "B", "HASIL"):
            chip = tk.Frame(self.metrik, bg=PANEL_2, padx=9, pady=6)
            chip.pack(side="left", fill="x", expand=True, padx=(0, 5))
            label = tk.Label(
                chip, text=f"n({nama})  —", bg=PANEL_2, fg=BLUE if nama != "HASIL" else GREEN,
                font=("Segoe UI", 8, "bold"), anchor="w",
            )
            label.pack(fill="x")
            self.label_metrik[nama] = label

        area = tk.Frame(card, bg="#121A29", highlightthickness=1, highlightbackground=BORDER)
        area.pack(fill="both", expand=True)
        self.teks_hasil = tk.Text(
            area, height=6, wrap="word", bg="#121A29", fg=TEXT,
            relief="flat", bd=0, padx=11, pady=9,
            font=("Segoe UI", 9), state="disabled",
            insertbackground=TEXT, cursor="arrow",
        )
        self.teks_hasil.pack(side="left", fill="both", expand=True)
        scrollbar = ttk.Scrollbar(area, orient="vertical", command=self.teks_hasil.yview)
        scrollbar.pack(side="right", fill="y")
        self.teks_hasil.configure(yscrollcommand=scrollbar.set)

        self.teks_hasil.tag_configure("judul", foreground=GREEN, font=("Segoe UI", 10, "bold"), spacing3=5)
        self.teks_hasil.tag_configure("label", foreground=BLUE, font=("Segoe UI", 8, "bold"), spacing1=5)
        self.teks_hasil.tag_configure("isi", foreground=TEXT, font=("Consolas", 9), lmargin1=5, lmargin2=5)
        self.teks_hasil.tag_configure("info", foreground=MUTED, font=("Segoe UI", 8), lmargin1=5, lmargin2=5)
        self.teks_hasil.tag_configure("error", foreground=RED, font=("Segoe UI", 9, "bold"))

        tombol_frame = tk.Frame(card, bg=PANEL)
        tombol_frame.pack(fill="x", pady=(8, 0))
        self.tombol_salin = self._buat_tombol(
            tombol_frame, "SALIN HASIL LENGKAP", self.salin_hasil,
            warna="#29413F", fg=GREEN, tebal=True,
        )
        self.tombol_salin.pack(side="left")

    def _bangun_diagram(self, induk) -> None:
        card = self._card(induk, 13)
        card.grid(row=0, column=0, sticky="nsew", pady=(0, 10))
        self._judul_card(card, "DIAGRAM VENN", "Warna hijau menandakan wilayah yang menjadi hasil operasi.")

        self.canvas = tk.Canvas(
            card, width=520, height=280, bg="#121A29",
            highlightthickness=0, bd=0,
        )
        self.canvas.pack(fill="both", expand=True)

        # Geometri diagram. Lingkaran digambar sebagai objek Canvas, bukan bitmap piksel.
        self.vw, self.vh = 520, 280
        self.ax, self.bx, self.py, self.radius = 215, 305, 140, 94
        self.ruang = (20, 18, 500, 262)
        self.item_ruang = self.canvas.create_rectangle(
            *self.ruang, fill=WARNA_WILAYAH[0], outline="#697A98", width=1.5,
            dash=(5, 3),
        )

        self.item_a = self.canvas.create_oval(
            self.ax - self.radius, self.py - self.radius,
            self.ax + self.radius, self.py + self.radius,
            fill=WARNA_WILAYAH[1], outline="",
        )
        self.item_b = self.canvas.create_oval(
            self.bx - self.radius, self.py - self.radius,
            self.bx + self.radius, self.py + self.radius,
            fill=WARNA_WILAYAH[2], outline="",
        )
        self.item_irisan = self.canvas.create_polygon(
            *self._titik_lensa(), fill=WARNA_WILAYAH[3], outline="",
            smooth=True, splinesteps=24,
        )

        # Garis tepi kedua lingkaran ditaruh paling atas agar bentuk tetap terbaca.
        self.canvas.create_oval(
            self.ax - self.radius, self.py - self.radius,
            self.ax + self.radius, self.py + self.radius,
            outline=BLUE, width=2,
        )
        self.canvas.create_oval(
            self.bx - self.radius, self.py - self.radius,
            self.bx + self.radius, self.py + self.radius,
            outline=PURPLE, width=2,
        )

        self.item_label_u = self.canvas.create_text(
            38, 32, text="U", fill=TEXT, font=("Segoe UI", 10, "bold"), anchor="w",
        )
        self.canvas.create_text(160, 62, text="A", fill=BLUE, font=("Segoe UI", 12, "bold"))
        self.canvas.create_text(360, 62, text="B", fill=PURPLE, font=("Segoe UI", 12, "bold"))

        self.item_teks_wilayah = {
            1: self.canvas.create_text(166, 146, text="—", width=112, justify="center", fill=TEXT,
                                       font=("Consolas", 9, "bold")),
            2: self.canvas.create_text(354, 146, text="—", width=112, justify="center", fill=TEXT,
                                       font=("Consolas", 9, "bold")),
            3: self.canvas.create_text(260, 146, text="—", width=105, justify="center", fill=TEXT,
                                       font=("Consolas", 9, "bold")),
            0: self.canvas.create_text(260, 31, text="U belum diisi", width=170, justify="center", fill=MUTED,
                                       font=("Segoe UI", 8, "italic")),
        }

        self.label_diagram = tk.Label(
            card, text="Belum ada operasi yang dihitung.", bg=PANEL, fg=MUTED,
            font=("Segoe UI", 8), anchor="w", justify="left", wraplength=520,
        )
        self.label_diagram.pack(fill="x", pady=(8, 0))

        legenda = tk.Frame(card, bg=PANEL)
        legenda.pack(fill="x", pady=(9, 0))
        self._buat_legenda(legenda, BLUE, "A saja")
        self._buat_legenda(legenda, GREEN, "Irisan")
        self._buat_legenda(legenda, PURPLE, "B saja")
        self._buat_legenda(legenda, MUTED, "Di luar A dan B")
        tk.Label(
            card, text="∪ Gabungan   ∩ Irisan   − Selisih   △ Beda setangkup   ᶜ Komplemen",
            bg=PANEL, fg="#8394AD", font=("Segoe UI", 8), anchor="w",
        ).pack(fill="x", pady=(7, 0))

    def _buat_legenda(self, induk, warna: str, teks: str) -> None:
        baris = tk.Frame(induk, bg=PANEL)
        baris.pack(side="left", padx=(0, 12))
        tk.Label(baris, text="●", bg=PANEL, fg=warna, font=("Segoe UI", 9)).pack(side="left")
        tk.Label(baris, text=teks, bg=PANEL, fg=MUTED, font=("Segoe UI", 7)).pack(side="left", padx=(3, 0))

    def _bangun_footer(self, induk) -> None:
        footer = tk.Frame(induk, bg=BG)
        footer.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        footer.grid_columnconfigure(0, weight=1)
        self.label_status = tk.Label(
            footer, text="", bg=BG, fg=MUTED,
            font=("Segoe UI", 8), anchor="w",
        )
        self.label_status.grid(row=0, column=0, sticky="w")
        tk.Label(
            footer, text="ENTER: hitung  •  CTRL+ENTER: hitung  •  ESC: reset",
            bg=BG, fg="#74839C", font=("Segoe UI", 8), anchor="e",
        ).grid(row=0, column=1, sticky="e")

    # ------------------------------------------------------------------
    # Diagram Venn
    # ------------------------------------------------------------------

    def _titik_lensa(self) -> list[float]:
        """Buat poligon pendekatan lengkungan untuk daerah irisan dua lingkaran."""
        d = self.bx - self.ax
        tinggi = math.sqrt(max(0, self.radius**2 - (d / 2) ** 2))
        sudut = math.degrees(math.atan2(tinggi, d / 2))
        titik = []

        # Busur lingkaran A: titik potong atas -> sisi kanan -> titik potong bawah.
        for i in range(31):
            a = math.radians(-sudut + (2 * sudut * i / 30))
            titik.extend((self.ax + self.radius * math.cos(a), self.py + self.radius * math.sin(a)))

        # Busur lingkaran B: titik potong bawah -> sisi kiri -> titik potong atas.
        for i in range(31):
            a = math.radians(180 - sudut + (2 * sudut * i / 30))
            titik.extend((self.bx + self.radius * math.cos(a), self.py + self.radius * math.sin(a)))
        return titik

    def _render_diagram(self, nama: str | None, data: dict[str, set] | None) -> None:
        """Perbarui warna dan isi setiap wilayah diagram tanpa membuat ulang Canvas."""
        arsiran = set(OPERASI[nama]["wilayah"]) if nama else set()
        warna = {
            wilayah: GREEN if wilayah in arsiran else WARNA_WILAYAH[wilayah]
            for wilayah in range(4)
        }

        self.canvas.itemconfigure(self.item_ruang, fill=warna[0])
        self.canvas.itemconfigure(self.item_a, fill=warna[1])
        self.canvas.itemconfigure(self.item_b, fill=warna[2])
        self.canvas.itemconfigure(self.item_irisan, fill=warna[3])

        if data is None:
            A, B, U = set(), set(), None
        else:
            A = data.get("A", set())
            B = data.get("B", set())
            U = data.get("U")

        wilayah = wilayah_elemen(A, B, U)
        for nomor in (1, 2, 3):
            self.canvas.itemconfigure(
                self.item_teks_wilayah[nomor],
                text=ringkas(wilayah[nomor]),
                fill="#10231F" if nomor in arsiran else TEXT,
            )

        if U is None:
            teks_luar = "U belum diisi"
        else:
            teks_luar = ringkas(wilayah.get(0, set()), maks=5)
        self.canvas.itemconfigure(
            self.item_teks_wilayah[0],
            text=teks_luar,
            fill="#10231F" if 0 in arsiran else MUTED,
        )
        self.canvas.itemconfigure(
            self.item_label_u,
            text="U" if U is not None else "U (opsional)",
        )

        if nama:
            self.label_diagram.configure(
                text=f"Area hijau: {OPERASI[nama]['simbol']}. "
                     f"A saja: {len(wilayah[1])} anggota  •  "
                     f"Irisan: {len(wilayah[3])} anggota  •  "
                     f"B saja: {len(wilayah[2])} anggota."
            )
        else:
            self.label_diagram.configure(text="Pilih salah satu operasi untuk mengarsir wilayah hasil.")

    # ------------------------------------------------------------------
    # Hasil, validasi, dan aksi
    # ------------------------------------------------------------------

    def _set_status(self, pesan: str, warna: str = MUTED) -> None:
        self.label_status.configure(text=pesan, fg=warna)

    def _tulis_hasil(self, bagian: list[tuple[str, str]]) -> None:
        self.teks_hasil.configure(state="normal")
        self.teks_hasil.delete("1.0", "end")
        for isi, tag in bagian:
            self.teks_hasil.insert("end", isi, tag)
        self.teks_hasil.configure(state="disabled")
        self.teks_hasil.yview_moveto(0)

    def _data_diagram(self, nama: str, data: dict[str, set]) -> dict[str, set]:
        """Lengkapi set yang tidak dipakai operasi bila input opsionalnya valid."""
        hasil = dict(data)
        for kolom in ("A", "B", "U"):
            if kolom in hasil or not self.var[kolom].get().strip():
                continue
            try:
                hasil[kolom] = baca_himpunan(self.var[kolom].get(), kolom)
            except InputError:
                # Input yang tidak relevan tidak boleh menggagalkan operasi.
                pass
        # Himpunan tambahan hanya masuk ke diagram jika masih berada di dalam U.
        if "U" in hasil:
            for key in ("A", "B"):
                if key in hasil and key not in data and not hasil[key] <= hasil["U"]:
                    hasil.pop(key)
        return hasil

    def _buat_rincian(
        self, nama: str, data: dict[str, set], hasil: set, data_venn: dict[str, set]
    ) -> list[tuple[str, str]]:
        detail = OPERASI[nama]
        bagian: list[tuple[str, str]] = []
        bagian.append((f"{detail['label']}  ·  {detail['simbol']}\n", "judul"))
        bagian.append(("RUMUS / OPERASI\n", "label"))
        bagian.append((f"{detail['simbol']}\n", "isi"))
        bagian.append(("DATA YANG DIGUNAKAN\n", "label"))
        for key in detail["dipakai"]:
            bagian.append((f"{key} = {format_himpunan(data[key], 35)}\n", "isi"))
        if "U" in data and "U" not in detail["dipakai"]:
            bagian.append((f"U = {format_himpunan(data['U'], 35)}  (validasi semesta)\n", "isi"))

        bagian.append(("PENJELASAN\n", "label"))
        bagian.append((detail["deskripsi"] + "\n", "info"))
        if nama == "Symmetric Difference":
            bagian.append((f"A − B = {format_himpunan(data['A'] - data['B'], 35)}\n", "isi"))
            bagian.append((f"B − A = {format_himpunan(data['B'] - data['A'], 35)}\n", "isi"))
            bagian.append(("Gabungkan kedua selisih tersebut.\n", "info"))
        elif nama in ("Complement A", "Complement B"):
            target = "A" if nama == "Complement A" else "B"
            bagian.append((f"U − {target} = semua anggota U selain anggota {target}.\n", "info"))

        bagian.append(("HASIL\n", "label"))
        bagian.append((format_himpunan(hasil, MAKS_TAMPIL) + "\n", "isi"))
        bagian.append((f"Kardinalitas hasil: n(hasil) = {len(hasil):,}\n", "info"))
        if len(hasil) > MAKS_TAMPIL:
            bagian.append((
                f"Tampilan dibatasi {MAKS_TAMPIL} anggota. Tombol salin mengambil hasil lengkap.\n",
                "info",
            ))

        # Diagram boleh menampilkan himpunan opsional yang tidak dipakai dalam operasi.
        # Karena itu pembagian wilayah mengikuti data_venn, sedangkan hasil tetap
        # dihitung hanya dari data yang diwajibkan oleh operasi.
        for key in ("A", "B", "U"):
            if key in data_venn and key not in data and key in ("A", "B"):
                bagian.append((
                    f"{key} = {format_himpunan(data_venn[key], 30)} (visualisasi saja; tidak memengaruhi hasil)\n",
                    "info",
                ))
        wilayah = wilayah_elemen(
            data_venn.get("A", set()), data_venn.get("B", set()), data_venn.get("U")
        )
        bagian.append(("PEMBAGIAN WILAYAH VENN\n", "label"))
        bagian.append((f"A saja       = {format_himpunan(wilayah[1], 30)}\n", "isi"))
        bagian.append((f"A ∩ B        = {format_himpunan(wilayah[3], 30)}\n", "isi"))
        bagian.append((f"B saja       = {format_himpunan(wilayah[2], 30)}\n", "isi"))
        if "U" in data:
            bagian.append((f"Di luar A∪B = {format_himpunan(wilayah.get(0, set()), 30)}\n", "isi"))
        return bagian

    def hitung(self, nama: str) -> None:
        self.operasi_terakhir = nama
        for kolom in self.entri.values():
            kolom.configure(bg="#111827")
        self._tandai_operasi(nama)

        teks = {key: variable.get() for key, variable in self.var.items()}
        try:
            data = siapkan_data(nama, teks)
            hasil = FUNGSI_OPERASI[nama](data)
        except InputError as error:
            self.hasil_terakhir = None
            self.teks_salin = ""
            for key in error.kolom:
                if key in self.entri:
                    self.entri[key].configure(bg="#4A2634")
            if error.kolom:
                self.entri[error.kolom[0]].focus_set()
            self._tulis_hasil([(str(error) + "\n", "error")])
            self.label_metrik["HASIL"].configure(text="n(HASIL)  —")
            self._render_diagram(None, None)
            self._set_status("Periksa kembali input yang ditandai.", RED)
            return

        self.hasil_terakhir = hasil
        data_gambar = self._data_diagram(nama, data)
        self._render_diagram(nama, data_gambar)
        self._tulis_hasil(self._buat_rincian(nama, data, hasil, data_gambar))

        jumlah_A = len(data.get("A", set()))
        jumlah_B = len(data.get("B", set()))
        self.label_metrik["A"].configure(text=f"n(A)  {jumlah_A:,}" if "A" in data else "n(A)  —")
        self.label_metrik["B"].configure(text=f"n(B)  {jumlah_B:,}" if "B" in data else "n(B)  —")
        self.label_metrik["HASIL"].configure(text=f"n(HASIL)  {len(hasil):,}")

        simbol = OPERASI[nama]["simbol"]
        self.teks_salin = f"{simbol} = {format_himpunan(hasil)}"
        self._set_status(
            f"Berhasil menghitung {OPERASI[nama]['label'].lower()}. Hasil memiliki {len(hasil):,} anggota.",
            GREEN,
        )

    def _tandai_operasi(self, aktif: str) -> None:
        for nama, tombol in self.tombol_operasi.items():
            if nama == aktif:
                tombol.configure(bg=GREEN_DARK, fg=GREEN, activebackground=GREEN_DARK)
                # Nonaktifkan hover untuk tombol aktif agar warnanya tetap konsisten.
                tombol.bind("<Enter>", lambda _e, b=tombol: b.configure(bg=GREEN_DARK))
                tombol.bind("<Leave>", lambda _e, b=tombol: b.configure(bg=GREEN_DARK))
            else:
                tombol.configure(bg=PANEL_2, fg=TEXT, activebackground=BLUE)
                tombol.bind("<Enter>", lambda _e, b=tombol: b.configure(bg="#35445F"))
                tombol.bind("<Leave>", lambda _e, b=tombol: b.configure(bg=PANEL_2))

    def isi_contoh(self) -> None:
        contoh = {
            "A": "1, 2, 3, 4, 5",
            "B": "4, 5, 6, 7, 8",
            "U": "1, 2, 3, 4, 5, 6, 7, 8, 9",
        }
        for key, value in contoh.items():
            self.var[key].set(value)
        self._set_status("Contoh himpunan telah dimasukkan. Pilih operasi untuk melihat hasil.", BLUE)
        self.entri["A"].focus_set()

    def reset(self) -> None:
        self.operasi_terakhir = "Union"
        for variable in self.var.values():
            variable.set("")
        for kolom in self.entri.values():
            kolom.configure(bg="#111827")
        self.hasil_terakhir = None
        self.teks_salin = ""
        self._tandai_operasi("Union")
        for key in ("A", "B", "HASIL"):
            self.label_metrik[key].configure(text=f"n({key})  —")
        self._tulis_hasil([("Hasil perhitungan akan muncul di sini.\n", "info")])
        self._render_diagram(None, None)
        self._set_status("Input telah dibersihkan.")
        self.entri["A"].focus_set()

    def salin_hasil(self) -> None:
        if not self.teks_salin:
            self.root.bell()
            self._set_status("Belum ada hasil untuk disalin.", RED)
            return
        try:
            self.root.clipboard_clear()
            self.root.clipboard_append(self.teks_salin)
            self.root.update_idletasks()
        except tk.TclError:
            self._set_status("Clipboard tidak dapat diakses pada sesi ini.", RED)
            return

        if self._timer_salin is not None:
            self.root.after_cancel(self._timer_salin)
        self.tombol_salin.configure(text="TERSALIN ✓")
        self._set_status("Hasil lengkap berhasil disalin ke clipboard.", GREEN)
        self._timer_salin = self.root.after(
            1400, lambda: self.tombol_salin.configure(text="SALIN HASIL LENGKAP")
        )

    def _atur_shortcut(self) -> None:
        self.root.bind("<Return>", lambda _event: self.hitung(self.operasi_terakhir))
        self.root.bind("<Control-Return>", lambda _event: self.hitung(self.operasi_terakhir))
        self.root.bind("<Escape>", lambda _event: self.reset())


# ============================================================================
# 3. TITIK MASUK PROGRAM
# ============================================================================


def atur_dpi_windows() -> None:
    """Usahakan tampilan tajam pada Windows; aman diabaikan pada OS lain."""
    if not sys.platform.startswith("win"):
        return
    try:
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


def main() -> None:
    atur_dpi_windows()
    root = tk.Tk()
    Aplikasi(root)
    root.mainloop()


if __name__ == "__main__":
    if "--uji" in sys.argv or "--test" in sys.argv:
        uji()
    else:
        main()
