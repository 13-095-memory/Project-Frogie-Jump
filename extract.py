"""
extract_gif_to_png.py
----------------------
Jalankan SEKALI di komputer lokal Anda (bukan di browser/pygbag) untuk
mengubah setiap file .gif di folder Image/ menjadi sequence file PNG
terpisah per-frame, disimpan di subfolder dengan nama yang sama.

Tujuan: menghilangkan ketergantungan PIL/Pillow saat runtime di pygbag,
karena pygame native (pygame.image.load) sudah pasti didukung pygbag
tanpa risiko kompatibilitas WASM.

Cara pakai:
    cd ke folder project (yang berisi folder Image/)
    python extract_gif_to_png.py

Hasil:
    Image/bumi yg cerah.gif      ->  Image/bumi_yg_cerah_frames/frame_0000.png, frame_0001.png, ...
    Image/main menu.gif          ->  Image/main_menu_frames/frame_0000.png, ...
    Image/complete2.gif          ->  Image/complete2_frames/frame_0000.png, ...
    Image/game over.gif          ->  Image/game_over_frames/frame_0000.png, ...

Juga menghasilkan file manifest.json di tiap folder frame, berisi jumlah
frame dan durasi asli (ms) per frame dari GIF asli, supaya animasi tetap
bisa direplikasi timing-nya secara presisi.
"""

import os
import json
import re
from PIL import Image

# Daftar file GIF yang dipakai di Froggie-Jump.py (load_gif calls)
GIF_FILES = [
    "main menu.gif",
    "bumi yg cerah.gif",
    "complete2.gif",
    "game over.gif",
]

IMAGE_DIR = "Image"


def safe_folder_name(filename):
    """Ubah nama file jadi nama folder yang aman (tanpa spasi/ekstensi)."""
    name = os.path.splitext(filename)[0]
    name = re.sub(r"[^\w]+", "_", name).strip("_").lower()
    return f"{name}_frames"


def extract_gif(gif_path, output_dir):
    if not os.path.isfile(gif_path):
        print(f"  [SKIP] File tidak ditemukan: {gif_path}")
        return None

    os.makedirs(output_dir, exist_ok=True)
    gif = Image.open(gif_path)

    frame_count = 0
    durations = []

    while True:
        frame = gif.convert("RGBA")
        out_path = os.path.join(output_dir, f"frame_{frame_count:04d}.png")
        frame.save(out_path, "PNG")
        durations.append(gif.info.get("duration", 100))  # default 100ms kalau tidak ada info
        frame_count += 1
        try:
            gif.seek(gif.tell() + 1)
        except EOFError:
            break

    manifest = {
        "source_gif": os.path.basename(gif_path),
        "frame_count": frame_count,
        "durations_ms": durations,
    }
    with open(os.path.join(output_dir, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2)

    print(f"  [OK] {gif_path} -> {output_dir}/  ({frame_count} frame)")
    return manifest


def main():
    if not os.path.isdir(IMAGE_DIR):
        print(f"ERROR: folder '{IMAGE_DIR}/' tidak ditemukan di direktori saat ini.")
        print("Jalankan script ini dari root folder project Anda.")
        return

    print(f"Mengekstrak {len(GIF_FILES)} file GIF dari '{IMAGE_DIR}/' ...\n")

    summary = {}
    for gif_name in GIF_FILES:
        gif_path = os.path.join(IMAGE_DIR, gif_name)
        out_folder_name = safe_folder_name(gif_name)
        output_dir = os.path.join(IMAGE_DIR, out_folder_name)
        result = extract_gif(gif_path, output_dir)
        if result:
            summary[gif_name] = out_folder_name

    print("\nSelesai. Mapping folder hasil ekstraksi:")
    for gif_name, folder in summary.items():
        print(f"  '{gif_name}'  ->  Image/{folder}/")

    print("\nLangkah selanjutnya: update load_gif() di Froggie-Jump.py")
    print("untuk membaca dari folder PNG ini, bukan file .gif langsung.")


if __name__ == "__main__":
    main()