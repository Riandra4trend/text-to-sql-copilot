"""Reference data for the synthetic distributor: branches, products, segments, channels and return reasons.

Everything here is invented. Branch names are Indonesian cities with a generic "Cabang" prefix, products are
generic goods with no brand, and customers are pseudonymous codes generated elsewhere. Manager e-mail addresses
use the reserved ``example.invalid`` domain so they can never reach a real mailbox.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

WIB = "WIB"
WITA = "WITA"
WIT = "WIT"
UTC_OFFSET_HOURS = {WIB: 7, WITA: 8, WIT: 9}


@dataclass(frozen=True)
class Branch:
    branch_id: int
    code: str
    name: str
    city: str
    province: str
    region: str
    timezone: str
    opened_on: date
    size: float

    @property
    def manager_email(self) -> str:
        return f"kepala.{self.code.lower()}@example.invalid"


@dataclass(frozen=True)
class Product:
    product_id: int
    sku: str
    name: str
    category: str
    pack_size: str
    list_price: int
    unit_cost: int


BRANCHES: tuple[Branch, ...] = (
    Branch(1, "JKB", "Cabang Jakarta Barat", "Jakarta", "DKI Jakarta", "Jawa", WIB, date(2017, 3, 6), 1.4),
    Branch(2, "JKU", "Cabang Jakarta Utara", "Jakarta", "DKI Jakarta", "Jawa", WIB, date(2019, 7, 1), 1.2),
    Branch(3, "BDG", "Cabang Bandung", "Bandung", "Jawa Barat", "Jawa", WIB, date(2018, 2, 12), 1.1),
    Branch(4, "SMG", "Cabang Semarang", "Semarang", "Jawa Tengah", "Jawa", WIB, date(2019, 10, 7), 0.8),
    Branch(5, "SBY", "Cabang Surabaya", "Surabaya", "Jawa Timur", "Jawa", WIB, date(2017, 9, 4), 1.3),
    Branch(6, "MDN", "Cabang Medan", "Medan", "Sumatera Utara", "Sumatera", WIB, date(2020, 1, 13), 1.0),
    Branch(7, "PLG", "Cabang Palembang", "Palembang", "Sumatera Selatan", "Sumatera", WIB, date(2021, 5, 3), 0.7),
    Branch(8, "PNK", "Cabang Pontianak", "Pontianak", "Kalimantan Barat", "Kalimantan", WIB, date(2022, 8, 1), 0.5),
    Branch(9, "BPN", "Cabang Balikpapan", "Balikpapan", "Kalimantan Timur", "Kalimantan", WITA, date(2021, 11, 1), 0.6),
    Branch(10, "DPS", "Cabang Denpasar", "Denpasar", "Bali", "Bali dan Nusa Tenggara", WITA, date(2020, 6, 1), 0.8),
    Branch(11, "MKS", "Cabang Makassar", "Makassar", "Sulawesi Selatan", "Sulawesi", WITA, date(2019, 4, 1), 0.9),
    Branch(12, "JYP", "Cabang Jayapura", "Jayapura", "Papua", "Papua", WIT, date(2026, 3, 2), 0.3),
)

BAHAN_POKOK = "Bahan Pokok"
MAKANAN_INSTAN = "Makanan Instan"
MINUMAN = "Minuman"
MAKANAN_RINGAN = "Makanan Ringan"
SUSU = "Susu dan Olahan"
PERAWATAN_DIRI = "Perawatan Diri"
KEBERSIHAN = "Kebersihan Rumah"
BUMBU = "Bumbu dan Saus"

_PRODUCT_ROWS: tuple[tuple[str, str, str, str, int, int], ...] = (
    ("BP-001", "Beras Premium 5 kg", BAHAN_POKOK, "karung 5 kg", 78500, 69000),
    ("BP-002", "Beras Medium 10 kg", BAHAN_POKOK, "karung 10 kg", 128000, 114000),
    ("BP-003", "Minyak Goreng 2 L", BAHAN_POKOK, "pouch 2 L", 38900, 34200),
    ("BP-004", "Gula Pasir 1 kg", BAHAN_POKOK, "pak 1 kg", 17800, 15600),
    ("BP-005", "Tepung Terigu 1 kg", BAHAN_POKOK, "pak 1 kg", 13500, 11700),
    ("BP-006", "Telur Ayam isi 30", BAHAN_POKOK, "tray 30", 58000, 51500),
    ("MI-001", "Mi Instan Goreng", MAKANAN_INSTAN, "dus 40", 118000, 104000),
    ("MI-002", "Mi Instan Kuah Soto", MAKANAN_INSTAN, "dus 40", 112000, 99000),
    ("MI-003", "Bubur Instan Ayam", MAKANAN_INSTAN, "pak isi 5", 21500, 17600),
    ("MN-001", "Air Mineral 600 ml", MINUMAN, "dus 24", 52000, 43500),
    ("MN-002", "Teh Celup isi 25", MINUMAN, "kotak 25", 9800, 7900),
    ("MN-003", "Kopi Bubuk 200 g", MINUMAN, "pak 200 g", 24500, 19800),
    ("MN-004", "Teh Botol 350 ml", MINUMAN, "dus 24", 86000, 72000),
    ("MN-005", "Sirup Rasa Jeruk 460 ml", MINUMAN, "botol 460 ml", 21500, 17200),
    ("MR-001", "Keripik Singkong 150 g", MAKANAN_RINGAN, "pak 150 g", 12500, 9400),
    ("MR-002", "Biskuit Kelapa 300 g", MAKANAN_RINGAN, "kaleng 300 g", 15800, 12300),
    ("MR-003", "Wafer Cokelat 140 g", MAKANAN_RINGAN, "pak 140 g", 9900, 7600),
    ("MR-004", "Kacang Atom 250 g", MAKANAN_RINGAN, "pak 250 g", 14200, 11000),
    ("SU-001", "Susu UHT Cokelat 1 L", SUSU, "kotak 1 L", 19500, 16400),
    ("SU-002", "Susu Kental Manis 370 g", SUSU, "kaleng 370 g", 12800, 10700),
    ("SU-003", "Susu Bubuk 400 g", SUSU, "kotak 400 g", 48500, 41000),
    ("SU-004", "Keju Cheddar 165 g", SUSU, "kotak 165 g", 22500, 18600),
    ("SU-005", "Yogurt Stroberi 200 ml", SUSU, "botol 200 ml", 9500, 7300),
    ("PD-001", "Sabun Mandi Cair 450 ml", PERAWATAN_DIRI, "botol 450 ml", 26500, 20800),
    ("PD-002", "Sampo 340 ml", PERAWATAN_DIRI, "botol 340 ml", 31000, 24600),
    ("PD-003", "Pasta Gigi 190 g", PERAWATAN_DIRI, "tube 190 g", 14500, 11200),
    ("PD-004", "Sabun Batang isi 4", PERAWATAN_DIRI, "pak isi 4", 16900, 13100),
    ("KR-001", "Deterjen Bubuk 1,8 kg", KEBERSIHAN, "pak 1,8 kg", 42000, 35300),
    ("KR-002", "Cairan Pencuci Piring 780 ml", KEBERSIHAN, "pouch 780 ml", 15500, 12100),
    ("KR-003", "Pembersih Lantai 800 ml", KEBERSIHAN, "pouch 800 ml", 13900, 10800),
    ("KR-004", "Pewangi Pakaian 900 ml", KEBERSIHAN, "pouch 900 ml", 18700, 14600),
    ("BS-001", "Kecap Manis 600 ml", BUMBU, "botol 600 ml", 24800, 20300),
    ("BS-002", "Saus Sambal 340 ml", BUMBU, "botol 340 ml", 11600, 9000),
    ("BS-003", "Garam Beryodium 500 g", BUMBU, "pak 500 g", 4500, 3400),
    ("BS-004", "Bumbu Nasi Goreng isi 10", BUMBU, "renteng 10", 22000, 17500),
)

PRODUCTS: tuple[Product, ...] = tuple(
    Product(index, sku, name, category, pack, price, cost)
    for index, (sku, name, category, pack, price, cost) in enumerate(_PRODUCT_ROWS, start=1)
)

KELONTONG = "Toko Kelontong"
MINIMARKET = "Minimarket"
HOREKA = "Horeka"
GROSIR = "Grosir"
SEGMENT_SHARE = {KELONTONG: 0.55, MINIMARKET: 0.20, HOREKA: 0.15, GROSIR: 0.10}
SEGMENT_ORDER_WEIGHT = {KELONTONG: 1.0, MINIMARKET: 1.6, HOREKA: 1.2, GROSIR: 0.8}
SEGMENT_LINES = {KELONTONG: (2, 4), MINIMARKET: (3, 6), HOREKA: (2, 5), GROSIR: (3, 7)}
SEGMENT_QUANTITY = {KELONTONG: (1, 8), MINIMARKET: (4, 20), HOREKA: (2, 12), GROSIR: (10, 40)}
SEGMENT_CREDIT_LIMIT = {
    KELONTONG: (5_000_000, 15_000_000),
    MINIMARKET: (25_000_000, 75_000_000),
    HOREKA: (15_000_000, 50_000_000),
    GROSIR: (100_000_000, 300_000_000),
}
VOLUME_DISCOUNT_SEGMENTS = frozenset({MINIMARKET, GROSIR})
HOREKA_FAVOURITES = frozenset({BAHAN_POKOK, BUMBU, MINUMAN})

FIELD_SALES = "Sales Lapangan"
B2B_APP = "Aplikasi B2B"
PHONE_ORDER = "Telepon"

COMPLETED = "completed"
CANCELLED = "cancelled"

DAMAGED = "Rusak saat pengiriman"
EXPIRED = "Kedaluwarsa"
WRONG_ITEM = "Salah kirim"
OVERSTOCK = "Kelebihan stok"
RETURN_REASON_WEIGHTS: dict[str, tuple[tuple[str, float], ...]] = {
    SUSU: ((EXPIRED, 0.6), (DAMAGED, 0.2), (WRONG_ITEM, 0.1), (OVERSTOCK, 0.1)),
    MINUMAN: ((DAMAGED, 0.5), (EXPIRED, 0.15), (WRONG_ITEM, 0.2), (OVERSTOCK, 0.15)),
}
DEFAULT_RETURN_REASONS: tuple[tuple[str, float], ...] = (
    (DAMAGED, 0.35),
    (EXPIRED, 0.2),
    (WRONG_ITEM, 0.25),
    (OVERSTOCK, 0.2),
)
RETURN_CATEGORY_FACTOR = {SUSU: 2.2, MINUMAN: 1.4, MAKANAN_RINGAN: 1.2}
