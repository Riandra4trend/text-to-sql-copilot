import type { TErd } from "../shared/types/semantic";

export const ERD: TErd = {
	entities: [
		{
			name: "returns",
			kind: "fact",
			label_en: "Returns",
			label_id: "Retur",
			description: "",
			row_policy: "branch_id",
			columns: [
				{
					name: "return_id",
					type: "INTEGER",
					description: "",
					primary_key: true,
					references: null,
					visible_to: null,
				},
				{
					name: "order_id",
					type: "INTEGER",
					description: "",
					primary_key: false,
					references: "orders.order_id",
					visible_to: null,
				},
			],
			measures: [],
		},
		{
			name: "orders",
			kind: "fact",
			label_en: "Orders",
			label_id: "Pesanan",
			description: "",
			row_policy: "branch_id",
			columns: [
				{
					name: "order_id",
					type: "INTEGER",
					description: "",
					primary_key: true,
					references: null,
					visible_to: null,
				},
				{
					name: "branch_id",
					type: "INTEGER",
					description: "",
					primary_key: false,
					references: "branches.branch_id",
					visible_to: null,
				},
			],
			measures: [],
		},
		{
			name: "branches",
			kind: "dimension",
			label_en: "Branches",
			label_id: "Cabang",
			description: "",
			row_policy: "branch_id",
			columns: [
				{
					name: "branch_id",
					type: "INTEGER",
					description: "",
					primary_key: true,
					references: null,
					visible_to: null,
				},
			],
			measures: [],
		},
		{
			name: "products",
			kind: "dimension",
			label_en: "Products",
			label_id: "Produk",
			description: "",
			row_policy: null,
			columns: [
				{
					name: "product_id",
					type: "INTEGER",
					description: "",
					primary_key: true,
					references: null,
					visible_to: null,
				},
			],
			measures: [],
		},
	],
	relations: [
		{
			source: "returns",
			source_column: "order_id",
			target: "orders",
			target_column: "order_id",
			cardinality: "many_to_one",
		},
		{
			source: "orders",
			source_column: "branch_id",
			target: "branches",
			target_column: "branch_id",
			cardinality: "many_to_one",
		},
	],
};
