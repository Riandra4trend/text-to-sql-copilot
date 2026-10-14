import { A, D } from "@mobily/ts-belt";
import type { TErd, TErdColumn, TErdEntity, TErdRelation } from "../../../shared/types/semantic";

export type TBox = {
	entity: TErdEntity;
	x: number;
	y: number;
	width: number;
	height: number;
	column: number;
};
export type TLayout = { boxes: TBox[]; width: number; height: number };

export const BOX_WIDTH = 214;
export const HEADER = 34;
export const ROW = 20;
const PADDING = 8;
const GAP_X = 120;
const GAP_Y = 28;
const COLUMNS = 3;
const MARGIN = 12;

export const boxHeight = (entity: TErdEntity): number => HEADER + entity.columns.length * ROW + PADDING;

export const layers = (erd: TErd): Record<string, number> => {
	const depth: Record<string, number> = D.fromPairs(
		A.map(erd.entities, (e: TErdEntity): [string, number] => [e.name, 0]),
	);
	A.forEach(A.range(0, erd.entities.length), (): void => {
		A.forEach(erd.relations, (relation: TErdRelation): void => {
			depth[relation.target] = Math.max(depth[relation.target] ?? 0, (depth[relation.source] ?? 0) + 1);
		});
	});
	return depth;
};

const columnHeight = (entities: TErdEntity[]): number =>
	A.reduce(entities, 0, (sum: number, entity: TErdEntity): number => sum + boxHeight(entity)) +
	Math.max(0, entities.length - 1) * GAP_Y;

const splits = (count: number): Array<[number, number]> =>
	A.flat(
		A.map(
			A.range(1, count - 2),
			(first: number): Array<[number, number]> =>
				A.map(A.range(first + 1, count - 1), (second: number): [number, number] => [first, second]) as Array<
					[number, number]
				>,
		),
	) as Array<[number, number]>;

export const columns = (erd: TErd): TErdEntity[][] => {
	const depth = layers(erd);
	const top = A.reduce(erd.entities, 0, (max: number, e: TErdEntity): number =>
		Math.max(max, depth[e.name] ?? 0),
	);
	const byLayer = A.map(
		A.range(0, top),
		(layer: number): TErdEntity[] =>
			A.filter(erd.entities, (e: TErdEntity): boolean => depth[e.name] === layer) as TErdEntity[],
	) as TErdEntity[][];
	if (byLayer.length <= COLUMNS) {
		return byLayer;
	}
	const candidates = A.map(splits(byLayer.length), ([first, second]): TErdEntity[][] => [
		A.flat(A.take(byLayer, first)) as TErdEntity[],
		A.flat(A.slice(byLayer, first, second - first)) as TErdEntity[],
		A.flat(A.drop(byLayer, second)) as TErdEntity[],
	]);
	const tallest = (option: TErdEntity[][]): number =>
		A.reduce(option, 0, (max: number, column: TErdEntity[]): number => Math.max(max, columnHeight(column)));
	return A.reduce(
		candidates,
		candidates[0] ?? byLayer,
		(best: TErdEntity[][], option: TErdEntity[][]): TErdEntity[][] =>
			tallest(option) < tallest(best) ? option : best,
	);
};

export const layout = (erd: TErd): TLayout => {
	const grouped = columns(erd);
	const height = A.reduce(grouped, 0, (max: number, column: TErdEntity[]): number =>
		Math.max(max, columnHeight(column)),
	);
	const boxes = A.flat(
		A.mapWithIndex(grouped, (index: number, column: TErdEntity[]): TBox[] => {
			const offset = (height - columnHeight(column)) / 2;
			return A.reduce(column, [] as TBox[], (placed: TBox[], entity: TErdEntity): TBox[] => {
				const previous = A.last(placed);
				const y = previous ? previous.y + previous.height + GAP_Y : MARGIN + offset;
				const x = MARGIN + index * (BOX_WIDTH + GAP_X);
				return [...placed, { entity, x, y, width: BOX_WIDTH, height: boxHeight(entity), column: index }];
			});
		}),
	) as TBox[];
	return {
		boxes,
		width: MARGIN * 2 + grouped.length * BOX_WIDTH + (grouped.length - 1) * GAP_X,
		height: height + MARGIN * 2,
	};
};

export const rowY = (box: TBox, column: string): number => {
	const index = A.getIndexBy(box.entity.columns, (item: TErdColumn): boolean => item.name === column) ?? 0;
	return box.y + HEADER + index * ROW + ROW / 2;
};
