const EN = {
	TITLE: "Guardrails",
	SUBTITLE:
		"Every statement, whoever wrote it, is parsed into a syntax tree and checked before it runs. Refusals are final, so a model cannot probe the rules.",
	LIMITS: "Limits",
	MAX_ROWS: "Rows returned at most",
	BUDGET: "Plan estimate budget",
	BUDGET_UNIT: "rows in any step",
	TIMEOUT: "Statement timeout",
	SECONDS: "s",
	RETRIES: "Model corrections",
	FUNCTIONS: "Allowed functions",
	ROLES: "Roles",
	ROLE: "Role",
	ROW_SCOPE: "Row scope",
	SCOPE_ALL: "All branches",
	SCOPE_BRANCHES: "Own branches",
	HIDDEN_COLUMNS: "Hidden columns",
	HIDDEN_MEASURES: "Hidden measures",
	NONE: "None",
	POLICIES: "Row-level security",
	POLICIES_BODY:
		"Each reference to these tables becomes a subquery filtered to the user's branches, under the same alias.",
	TABLE: "Table",
	RULE: "Filter",
	TRY: "Try the guardrails",
	TRY_BODY: "Run a statement through the checks as the selected persona. Nothing here executes.",
	TRY_REFUSED: "Refused",
	TRY_PASSED: "Passes",
	CHECKS: "What is checked",
	CHECK_1: "One statement, and a SELECT or a set operation at the root",
	CHECK_2: "No write, file, extension or setting operation anywhere in the tree, CTEs included",
	CHECK_3:
		"Tables and columns from the semantic layer only, per role, every column read by name, and no CTE or alias named after a table",
	CHECK_4: "Functions from an allow-list; table functions such as read_csv refused",
	CHECK_5: "Joins must link both sides unless one side is provably small",
	CHECK_6:
		"Every table narrowed by a rewrite to the columns and rows the user may see, a LIMIT enforced, the plan priced before running",
} as const;

const ID: Record<keyof typeof EN, string> = {
	TITLE: "Guardrail",
	SUBTITLE:
		"Setiap perintah, siapa pun penulisnya, diurai menjadi pohon sintaksis dan diperiksa sebelum dijalankan. Penolakan bersifat final, sehingga model tidak dapat menguji aturan.",
	LIMITS: "Batas",
	MAX_ROWS: "Baris maksimum yang dikembalikan",
	BUDGET: "Anggaran estimasi rencana",
	BUDGET_UNIT: "baris di setiap langkah",
	TIMEOUT: "Batas waktu perintah",
	SECONDS: "dtk",
	RETRIES: "Koreksi oleh model",
	FUNCTIONS: "Fungsi yang diizinkan",
	ROLES: "Peran",
	ROLE: "Peran",
	ROW_SCOPE: "Cakupan baris",
	SCOPE_ALL: "Semua cabang",
	SCOPE_BRANCHES: "Cabang sendiri",
	HIDDEN_COLUMNS: "Kolom tersembunyi",
	HIDDEN_MEASURES: "Ukuran tersembunyi",
	NONE: "Tidak ada",
	POLICIES: "Keamanan tingkat baris",
	POLICIES_BODY:
		"Setiap rujukan ke tabel ini menjadi subkueri yang disaring ke cabang pengguna, dengan alias yang sama.",
	TABLE: "Tabel",
	RULE: "Saringan",
	TRY: "Uji guardrail",
	TRY_BODY:
		"Jalankan perintah melalui pemeriksaan sebagai persona terpilih. Tidak ada yang dieksekusi di sini.",
	TRY_REFUSED: "Ditolak",
	TRY_PASSED: "Lolos",
	CHECKS: "Yang diperiksa",
	CHECK_1: "Satu perintah, dan SELECT atau operasi himpunan di akar",
	CHECK_2: "Tidak ada operasi tulis, berkas, ekstensi atau pengaturan di mana pun dalam pohon, termasuk CTE",
	CHECK_3:
		"Hanya tabel dan kolom dari lapisan semantik, per peran, setiap kolom dibaca dengan namanya, dan tidak ada CTE atau alias yang memakai nama tabel",
	CHECK_4: "Fungsi dari daftar izin; fungsi tabel seperti read_csv ditolak",
	CHECK_5: "Join harus menghubungkan kedua sisi kecuali satu sisi terbukti kecil",
	CHECK_6:
		"Setiap tabel dipersempit lewat penulisan ulang ke kolom dan baris yang boleh dilihat pengguna, LIMIT ditegakkan, rencana dihitung sebelum dijalankan",
};

export const GUARDRAILS_MESSAGE = { en: EN, id: ID } as const;
