import { A } from "@mobily/ts-belt";
import { describe, expect, it } from "vitest";
import { ERD } from "../../../test/erd-fixture";
import { columns, HEADER, layers, layout, ROW, rowY, type TBox } from "./erd-layout";

describe("ERD layout", (): void => {
	it("puts each table one layer after the tables that reference it", (): void => {
		expect(layers(ERD)).toEqual({ returns: 0, orders: 1, branches: 2, products: 0 });
	});

	it("never uses more than three columns", (): void => {
		expect(columns(ERD).length).toBeLessThanOrEqual(3);
	});

	it("places boxes in a column without overlap", (): void => {
		const placed = layout(ERD);
		const byColumn = A.groupBy(placed.boxes, (box: TBox): string => String(box.column));
		A.forEach(Object.values(byColumn), (boxes: readonly TBox[] | undefined): void => {
			const ordered = A.sort(boxes ?? [], (a: TBox, b: TBox): number => a.y - b.y);
			A.forEachWithIndex(A.drop(ordered, 1), (index: number, box: TBox): void => {
				const previous = ordered[index];
				expect(box.y).toBeGreaterThan((previous?.y ?? 0) + (previous?.height ?? 0));
			});
		});
		expect(placed.width).toBeGreaterThan(0);
	});

	it("anchors a join at the row of its column", (): void => {
		const box = A.find(layout(ERD).boxes, (item: TBox): boolean => item.entity.name === "orders");
		expect(box).toBeDefined();
		if (box) {
			expect(rowY(box, "branch_id")).toBe(box.y + HEADER + ROW + ROW / 2);
		}
	});
});
