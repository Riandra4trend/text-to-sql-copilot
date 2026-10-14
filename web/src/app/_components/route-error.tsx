import { type FC, type ReactElement, useEffect } from "react";
import { Link, useRouteError } from "react-router-dom";
import { StatePanel } from "../../components/states";
import { TONE } from "../../components/tone";
import { LOG_EVENT, logger } from "../../lib/logger";
import { APP_MESSAGE } from "../../messages/app/message";
import { ROUTE } from "../../shared/routes";
import { useCopy } from "../_hooks/use-preferences";

export const RouteError: FC = (): ReactElement => {
	const error = useRouteError();
	const copy = useCopy(APP_MESSAGE);
	useEffect((): void => {
		logger.error(LOG_EVENT.RENDER_FAILED, { kind: error instanceof Error ? error.name : typeof error });
	}, [error]);
	return (
		<StatePanel tone={TONE.ERROR} title={copy.RENDER_FAILED_TITLE} body={copy.RENDER_FAILED_BODY}>
			<Link to={ROUTE.WORKSPACE}>{copy.BACK_HOME}</Link>
		</StatePanel>
	);
};
