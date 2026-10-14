export type TMeasureInfo = {
	name: string;
	label_en: string;
	label_id: string;
	kind: string;
	definition_en: string;
	definition_id: string;
	formula: string;
	time: string | null;
	format: string;
	owner: string;
	contact: string;
	synonyms: string[];
	visible_to: string[] | null;
};

export type TDimensionInfo = {
	name: string;
	label_en: string;
	label_id: string;
	column: string;
	synonyms: string[];
	members: string[];
};

export type TPeriodInfo = {
	name: string;
	label_en: string;
	label_id: string;
	synonyms: string[];
	start: string;
	end: string;
};

export type TSemantic = {
	as_of: string;
	first_day: string;
	data_through: string;
	measures: TMeasureInfo[];
	dimensions: TDimensionInfo[];
	grains: { name: string; label_en: string; label_id: string; synonyms: string[] }[];
	periods: TPeriodInfo[];
};

export type TErdColumn = {
	name: string;
	type: string;
	description: string;
	primary_key: boolean;
	references: string | null;
	visible_to: string[] | null;
};

export type TErdEntity = {
	name: string;
	kind: string;
	label_en: string;
	label_id: string;
	description: string;
	row_policy: string | null;
	columns: TErdColumn[];
	measures: string[];
};

export type TErdRelation = {
	source: string;
	source_column: string;
	target: string;
	target_column: string;
	cardinality: string;
};

export type TErd = { entities: TErdEntity[]; relations: TErdRelation[] };
