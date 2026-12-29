"""Kiraan kekuatan kata laluan dan kos memori hash (dokumen 8 bahagian 5.2). Hanya matematik; tiada rahsia atau data pengguna.
Rumus dan sumber: scrypt guna 128 x N x r bait memori (RFC 7914; OWASP Password Storage Cheat Sheet: minimum N = 2^17, r = 8, p = 1).
Bit ruang carian ialah siling teori bagi kata laluan rawak sepenuhnya; kata laluan pilihan manusia jauh kurang rawak."""
import math

PRINTABLE_ASCII = 94  # aksara boleh cetak ASCII tanpa ruang (NIST SP 800-63B-4: pengesah patut menerima semuanya)


def scrypt_memory_bytes(n, r):
    """Memori yang diperlukan satu hash scrypt: 128 x N x r bait."""
    return 128 * n * r


def max_concurrent_hashes(ram_bytes, n, r):
    """Bilangan hash serentak paling banyak yang muat dalam ram_bytes (tidak termasuk memori aplikasi lain, jadi siling atas)."""
    return ram_bytes // scrypt_memory_bytes(n, r)


def search_space_bits(length, alphabet_size=PRINTABLE_ASCII):
    """Bit ruang carian teori kata laluan rawak: panjang x log2(saiz abjad)."""
    return length * math.log2(alphabet_size)


def grover_equivalent_bits(bits):
    """Pada kertas, algoritma Grover menghalakan carian paksa kasar kepada separuh bit (kuadratik). Bukan anggaran kos serangan sebenar."""
    return bits / 2
