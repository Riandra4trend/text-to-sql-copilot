import type { FC, ReactElement } from "react";
import { match } from "ts-pattern";
import { NAV_ICON, type TNavIcon } from "../_constants/nav";

type TNavIconProps = { icon: TNavIcon };

const SIZE = 18;
const VIEW_BOX = "0 0 24 24";

const paths = (icon: TNavIcon): ReactElement =>
	match(icon)
		.with(
			NAV_ICON.WORKSPACE,
			(): ReactElement => (
				<>
					<path d="M4 5h16v10H9l-5 4z" />
					<path d="M8 9h8M8 12h5" />
				</>
			),
		)
		.with(
			NAV_ICON.MODEL,
			(): ReactElement => (
				<>
					<rect x="3" y="4" width="7" height="6" rx="1" />
					<rect x="14" y="4" width="7" height="6" rx="1" />
					<rect x="8.5" y="14" width="7" height="6" rx="1" />
					<path d="M6.5 10v2h11v-2M12 12v2" />
				</>
			),
		)
		.with(
			NAV_ICON.GUARDRAILS,
			(): ReactElement => (
				<>
					<path d="M12 3l8 3v6c0 4.5-3.4 8-8 9-4.6-1-8-4.5-8-9V6z" />
					<path d="M8.5 12l2.5 2.5 4.5-5" />
				</>
			),
		)
		.with(
			NAV_ICON.EVALUATION,
			(): ReactElement => (
				<>
					<path d="M4 20V10M10 20V4M16 20v-7M22 20H2" />
				</>
			),
		)
		.exhaustive();

export const NavIcon: FC<TNavIconProps> = (props): ReactElement => (
	<svg
		width={SIZE}
		height={SIZE}
		viewBox={VIEW_BOX}
		fill="none"
		stroke="currentColor"
		strokeWidth="1.8"
		strokeLinecap="round"
		strokeLinejoin="round"
		aria-hidden="true"
	>
		{paths(props.icon)}
	</svg>
);
