const EN = {
	TITLE: "SQL",
	EXECUTED: "As executed",
	WRITTEN: "As written",
	EDIT: "Edit",
	EDITOR_LABEL: "SQL editor",
	CHECK: "Check",
	RUN: "Run",
	CHECKING: "Checking",
	RUNNING: "Running",
	COPY: "Copy",
	COPIED: "Copied",
	INJECTED: "Added by the guardrails",
	CHECK_PASSED: "Passes every guardrail. This is what would run:",
	EMPTY: "Ask a question or write SQL to see it here.",
	ESTIMATE: "Plan estimate",
	ESTIMATE_ROWS: "rows at most in any step",
} as const;

const ID: Record<keyof typeof EN, string> = {
	TITLE: "SQL",
	EXECUTED: "Seperti dijalankan",
	WRITTEN: "Seperti ditulis",
	EDIT: "Ubah",
	EDITOR_LABEL: "Editor SQL",
	CHECK: "Periksa",
	RUN: "Jalankan",
	CHECKING: "Memeriksa",
	RUNNING: "Menjalankan",
	COPY: "Salin",
	COPIED: "Tersalin",
	INJECTED: "Ditambahkan oleh guardrail",
	CHECK_PASSED: "Lolos semua guardrail. Inilah yang akan dijalankan:",
	EMPTY: "Ajukan pertanyaan atau tulis SQL untuk melihatnya di sini.",
	ESTIMATE: "Estimasi rencana",
	ESTIMATE_ROWS: "baris paling banyak di setiap langkah",
};

export const SQL_MESSAGE = { en: EN, id: ID } as const;
