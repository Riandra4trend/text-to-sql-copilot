import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { type FC, type ReactElement, type ReactNode, useState } from "react";
import { PreferencesProvider } from "./preferences-context";

type TProvidersProps = { children: ReactNode };

const STALE_MS = 60_000;

const makeClient = (): QueryClient =>
	new QueryClient({
		defaultOptions: {
			queries: { staleTime: STALE_MS, retry: 1, refetchOnWindowFocus: false },
			mutations: { retry: 0 },
		},
	});

export const Providers: FC<TProvidersProps> = (props): ReactElement => {
	const [client] = useState(makeClient);
	return (
		<QueryClientProvider client={client}>
			<PreferencesProvider>{props.children}</PreferencesProvider>
		</QueryClientProvider>
	);
};
