import { A } from "@mobily/ts-belt";
import type { FC, ReactElement } from "react";
import { Link, NavLink } from "react-router-dom";
import { formatDate } from "../../lib/format";
import { APP_MESSAGE } from "../../messages/app/message";
import { NO_MODEL } from "../../shared/domain";
import { ROUTE } from "../../shared/routes";
import type { THealth } from "../../shared/types/catalog";
import { APP_VERSION } from "../../shared/version";
import { NAV_ITEMS, type TNavItem } from "../_constants/nav";
import { useCopy, usePreferences } from "../_hooks/use-preferences";
import { NavIcon } from "./nav-icon";
import styles from "./shell.module.css";

type TSideNavProps = { health: THealth | undefined };
type TLinkState = { isActive: boolean };

const MARK_PATH = "M9 10h14M9 16h9M9 22h12";

export const SideNav: FC<TSideNavProps> = (props): ReactElement => {
	const copy = useCopy(APP_MESSAGE);
	const { locale } = usePreferences();
	const linkClass = (state: TLinkState): string =>
		state.isActive ? `${styles.link} ${styles.active}` : `${styles.link}`;
	return (
		<nav className={styles.nav} aria-label={copy.NAV_LABEL}>
			<Link to={ROUTE.WORKSPACE} className={styles.brand}>
				<span className={styles.mark} aria-hidden="true">
					<svg width="20" height="20" viewBox="0 0 32 32" fill="none" aria-hidden="true">
						<path d={MARK_PATH} stroke="currentColor" strokeWidth="2.8" strokeLinecap="round" />
					</svg>
				</span>
				<span>
					<span className={styles.brandName}>{copy.PRODUCT}</span>
					<br />
					<span className={styles.brandTagline}>{copy.TAGLINE}</span>
				</span>
			</Link>
			<ul className={styles.links}>
				{A.map(
					NAV_ITEMS,
					(item: TNavItem): ReactElement => (
						<li key={item.route}>
							<NavLink to={item.route} end className={linkClass}>
								<NavIcon icon={item.icon} />
								{copy[item.label]}
							</NavLink>
						</li>
					),
				)}
			</ul>
			<div className={styles.footer}>
				<span className={styles.synthetic}>{copy.SYNTHETIC}</span>
				<div className={styles.footerRow}>
					<span>{copy.DATA_THROUGH}</span>
					<span className={styles.footerValue}>
						{props.health ? formatDate(props.health.data_through, locale) : copy.LOADING}
					</span>
				</div>
				<div className={styles.footerRow}>
					<span>{copy.MODEL}</span>
					<span className={styles.footerValue}>
						{props.health && props.health.model !== NO_MODEL ? props.health.model : copy.MODEL_NONE}
					</span>
				</div>
				<div className={styles.footerRow}>
					<span>{copy.VERSION}</span>
					<span className={styles.footerValue}>{APP_VERSION}</span>
				</div>
			</div>
		</nav>
	);
};
