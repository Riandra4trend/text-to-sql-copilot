import type { FC, ReactElement } from "react";
import { Outlet } from "react-router-dom";
import { useAppMeta } from "../_hooks/use-app-meta";
import styles from "./shell.module.css";
import { SideNav } from "./side-nav";
import { TopBar } from "./top-bar";

export const AppShell: FC = (): ReactElement => {
	const meta = useAppMeta();
	return (
		<div className={styles.shell}>
			<SideNav health={meta.health} />
			<div className={styles.main}>
				<header className={styles.topbar}>
					<TopBar personas={meta.personas} />
				</header>
				<main className={styles.content}>
					<Outlet />
				</main>
			</div>
		</div>
	);
};
