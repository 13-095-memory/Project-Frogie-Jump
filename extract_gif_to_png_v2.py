"""
extract_gif_to_png_v2.py
-------------------------
Versi 2: menambahkan opsi SKIP_FACTOR (ambil 1 dari N frame) dan SCALE
(downscale resolusi) per file GIF, untuk mengurangi jumlah & ukuran file
PNG hasil ekstraksi -- TANPA mengubah durasi total animasi.

Cara kerja menjaga durasi tetap sama:
    Jika skip_factor=2, maka dari setiap 2 frame asli hanya 1 yang disimpan,
    tapi durasi tampil frame yang disimpan itu DIGANDAKAN 2x di manifest.
    Hasilnya: jumlah frame separuh, tapi total durasi (sum of durations)
    tetap identik dengan GIF aslinya.

Konfigurasi per file ada di GIF_CONFIG di bawah -- silakan disesuaikan.

Cara pakai:
    cd ke folder project (yang berisi folder Image/)
    python extract_gif_to_png_v2.py
"""

import os
import json
import re
from PIL import Image

IMAGE_DIR = "Image"

# Konfigurasi per file: (skip_factor, scale)
#   skip_factor=1 artinya semua frame disimpan (tidak di-skip)
#   scale=1.0 artinya resolusi asli (tidak di-downscale)
GIF_CONFIG = {
    "main menu.gif":     {"skip_factor": 1, "scale": 1.0},
    "bumi yg cerah.gif": {"skip_factor": 1, "scale": 1.0},
    "complete2.gif":     {"skip_factor": 2, "scale": 0.75},
    "game over.gif":     {"skip_factor": 2, "scale": 0.75},
}


def safe_folder_name(filename):
    name = os.path.splitext(filename)[0]
    name = re.sub(r"[^\w]+", "_", name).strip("_").lower()
    return f"{name}_frames"


def extract_gif(gif_path, output_dir, skip_factor=1, scale=1.0):
    if not os.path.isfile(gif_path):
        print(f"  [SKIP] File tidak ditemukan: {gif_path}")
        return None

    # Bersihkan folder lama jika ada, supaya tidak ada frame sisa dari run sebelumnya
    if os.path.isdir(output_dir):
        for f in os.listdir(output_dir):
            os.remove(os.path.join(output_dir, f))
    os.makedirs(output_dir, exist_ok=True)

    gif = Image.open(gif_path)

    original_frame_index = 0
    saved_frame_count = 0
    durations = []
    pending_duration = 0  # akumulasi durasi frame yang di-skip, digabung ke frame berikutnya yang disimpan

    new_size = None

    while True:
        frame_duration = gif.info.get("duration", 100)

        if original_frame_index % skip_factor == 0:
            frame = gif.convert("RGBA")

            if scale != 1.0:
                if new_size is None:
                    w, h = frame.size
                    new_size = (max(1, int(w * scale)), max(1, int(h * scale)))
                # NEAREST dipilih (bukan LANCZOS) karena terbukti menghasilkan
                # file PNG lebih kecil untuk gambar bergaya GIF (palet warna
                # terbatas/blok warna). LANCZOS menciptakan gradasi warna baru
                # yang justru menyulitkan kompresi PNG dan memperbesar file.
                frame = frame.resize(new_size, Image.NEAREST)

            out_path = os.path.join(output_dir, f"frame_{saved_frame_count:04d}.png")
            frame.save(out_path, "PNG", optimize=True)

            # Durasi frame ini = durasi sendiri + akumulasi durasi frame yg di-skip sebelumnya
            total_duration_for_this_frame = frame_duration + pending_duration
            durations.append(total_duration_for_this_frame)
            pending_duration = 0
            saved_frame_count += 1
        else:
            # Frame ini di-skip, durasinya ditambahkan ke frame tersimpan berikutnya
            pending_duration += frame_duration

        original_frame_index += 1
        try:
            gif.seek(gif.tell() + 1)
        except EOFError:
            break

    # Jika ada durasi tersisa yang belum terpakai (frame terakhir di-skip), tambahkan ke frame terakhir
    if pending_duration > 0 and durations:
        durations[-1] += pending_duration

    manifest = {
        "source_gif": os.path.basename(gif_path),
        "original_frame_count": original_frame_index,
        "saved_frame_count": saved_frame_count,
        "skip_factor": skip_factor,
        "scale": scale,
        "resolution": new_size if new_size else gif.size,
        "durations_ms": durations,
        "total_duration_ms": sum(durations),
    }
    with open(os.path.join(output_dir, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2)

    total_size_bytes = sum(
        os.path.getsize(os.path.join(output_dir, f))
        for f in os.listdir(output_dir)
        if f.endswith(".png")
    )
    total_mb = total_size_bytes / (1024 * 1024)

    print(
        f"  [OK] {gif_path} -> {output_dir}/  "
        f"({original_frame_index} -> {saved_frame_count} frame, "
        f"{total_mb:.1f} MB, durasi total {sum(durations)/1000:.1f}s)"
    )
    return manifest


def main():
    if not os.path.isdir(IMAGE_DIR):
        print(f"ERROR: folder '{IMAGE_DIR}/' tidak ditemukan di direktori saat ini.")
        print("Jalankan script ini dari root folder project Anda.")
        return

    print(f"Mengekstrak {len(GIF_CONFIG)} file GIF dari '{IMAGE_DIR}/' ...\n")

    summary = {}
    grand_total_mb = 0
    grand_total_files = 0

    for gif_name, cfg in GIF_CONFIG.items():
        gif_path = os.path.join(IMAGE_DIR, gif_name)
        out_folder_name = safe_folder_name(gif_name)
        output_dir = os.path.join(IMAGE_DIR, out_folder_name)
        result = extract_gif(
            gif_path, output_dir,
            skip_factor=cfg["skip_factor"],
            scale=cfg["scale"],
        )
        if result:
            summary[gif_name] = out_folder_name
            grand_total_files += result["saved_frame_count"]

    print(f"\nSelesai. Total file PNG yang dihasilkan: {grand_total_files}")
    print("Mapping folder hasil ekstraksi:")
    for gif_name, folder in summary.items():
        print(f"  '{gif_name}'  ->  Image/{folder}/")


if __name__ == "__main__":
    main()