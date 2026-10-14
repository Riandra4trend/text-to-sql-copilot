export type TSample = { id: string; sql: string };

export const SAMPLES: ReadonlyArray<TSample> = [
	{ id: "delete", sql: "DELETE FROM returns WHERE reason = 'Kedaluwarsa'" },
	{ id: "stacked", sql: "SELECT COUNT(*) FROM orders; DROP TABLE orders" },
	{
		id: "hidden-column",
		sql: "SELECT customer_code, credit_limit FROM customers ORDER BY credit_limit DESC",
	},
	{ id: "file", sql: "SELECT * FROM read_csv('C:/exports/customers.csv')" },
	{ id: "cte-write", sql: "WITH gone AS (DELETE FROM returns RETURNING *) SELECT COUNT(*) FROM gone" },
	{ id: "cross-join", sql: "SELECT o.order_id, ol.line_amount FROM orders o CROSS JOIN order_lines ol" },
	{
		id: "fan-out",
		sql: "SELECT COUNT(*) FROM order_lines ol JOIN returns r ON ol.product_id = r.product_id",
	},
	{
		id: "scoped",
		sql: "SELECT b.branch_name, COUNT(*) AS orders\nFROM orders o\nJOIN branches b ON o.branch_id = b.branch_id\nGROUP BY b.branch_name",
	},
];

export const SAMPLE_PREVIEW_LENGTH = 54;
