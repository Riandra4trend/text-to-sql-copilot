import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { type RenderResult, render } from "@testing-library/react";
import type { ReactElement } from "react";
import { MemoryRouter } from "react-router-dom";
import { PreferencesProvider } from "../app/preferences-context";
import { LOCALE, STORAGE_KEY, type TLocale } from "../shared/locale";

export const renderWithProviders = (ui: ReactElement, locale: TLocale = LOCALE.EN): RenderResult => {
	window.localStorage.setItem(STORAGE_KEY.LOCALE, locale);
	const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
	return render(
		<QueryClientProvider client={client}>
			<PreferencesProvider>
				<MemoryRouter>{ui}</MemoryRouter>
			</PreferencesProvider>
		</QueryClientProvider>,
	);
};
