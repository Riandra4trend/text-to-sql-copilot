import type { FC, ReactElement } from "react";
import { Link } from "react-router-dom";
import { useCopy } from "../../app/_hooks/use-preferences";
import { StatePanel } from "../../components/states";
import { TONE } from "../../components/tone";
import { APP_MESSAGE } from "../../messages/app/message";
import { ROUTE } from "../../shared/routes";

const NotFoundPage: FC = (): ReactElement => {
	const copy = useCopy(APP_MESSAGE);
	return (
		<StatePanel tone={TONE.NEUTRAL} title={copy.NOT_FOUND_TITLE} body={copy.NOT_FOUND_BODY}>
			<Link to={ROUTE.WORKSPACE}>{copy.BACK_HOME}</Link>
		</StatePanel>
	);
};

export default NotFoundPage;
