const EN = {
	TITLE: "Workspace",
	SUBTITLE: "Ask in Indonesian or English. Every answer comes from governed definitions, with its SQL.",
	QUESTION_LABEL: "Your question",
	QUESTION_PLACEHOLDER: "For example: Berapa penjualan bersih per cabang bulan lalu?",
	ASK: "Ask",
	ASKING: "Answering",
	EXAMPLES: "Try a question",
	EXAMPLE_PLANNER: "Planner",
	EXAMPLE_MODEL: "Demo model",
	EXAMPLE_REFUSAL: "Guardrail",
	WELCOME_TITLE: "Ask a business question",
	WELCOME_BODY:
		"The copilot reads your question against the semantic layer, compiles SQL from governed metric definitions when it can, and checks every statement before it runs.",
	STEP_1: "Match the words to measures, dimensions, members and periods",
	STEP_2: "Compile SQL from the semantic layer, or hand over to the model with only the needed slice",
	STEP_3: "Guard the SQL: one SELECT, allow-lists, row scope, LIMIT and a cost check",
	STEP_4: "Answer with a table, a chart, a plain explanation and the SQL",
	RECENT: "Recent questions",
	RECENT_EMPTY: "Questions you ask appear here.",
	RECENT_ANSWERED: "Answered",
	RECENT_REFUSED: "Not answered",
	LOADING: "Reading the question, compiling and checking the SQL",
} as const;

const ID: Record<keyof typeof EN, string> = {
	TITLE: "Ruang kerja",
	SUBTITLE:
		"Bertanya dalam bahasa Indonesia atau Inggris. Setiap jawaban berasal dari definisi terkelola, lengkap dengan SQL-nya.",
	QUESTION_LABEL: "Pertanyaan Anda",
	QUESTION_PLACEHOLDER: "Contoh: Berapa penjualan bersih per cabang bulan lalu?",
	ASK: "Tanya",
	ASKING: "Menjawab",
	EXAMPLES: "Coba pertanyaan",
	EXAMPLE_PLANNER: "Planner",
	EXAMPLE_MODEL: "Model demo",
	EXAMPLE_REFUSAL: "Guardrail",
	WELCOME_TITLE: "Ajukan pertanyaan bisnis",
	WELCOME_BODY:
		"Copilot mencocokkan pertanyaan Anda dengan lapisan semantik, menyusun SQL dari definisi metrik terkelola bila memungkinkan, dan memeriksa setiap perintah sebelum dijalankan.",
	STEP_1: "Cocokkan kata dengan ukuran, dimensi, anggota dan periode",
	STEP_2:
		"Susun SQL dari lapisan semantik, atau serahkan ke model hanya dengan potongan skema yang diperlukan",
	STEP_3: "Jaga SQL: satu SELECT, daftar izin, cakupan baris, LIMIT dan pemeriksaan biaya",
	STEP_4: "Jawab dengan tabel, grafik, penjelasan sederhana dan SQL-nya",
	RECENT: "Pertanyaan terakhir",
	RECENT_EMPTY: "Pertanyaan yang Anda ajukan muncul di sini.",
	RECENT_ANSWERED: "Terjawab",
	RECENT_REFUSED: "Tidak terjawab",
	LOADING: "Membaca pertanyaan, menyusun dan memeriksa SQL",
};

export const WORKSPACE_MESSAGE = { en: EN, id: ID } as const;
