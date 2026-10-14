import { A } from "@mobily/ts-belt";
import type { ChangeEvent, FC, ReactElement } from "react";
import { APP_MESSAGE } from "../../messages/app/message";
import { LOCALE, type TLocale } from "../../shared/locale";
import type { TPersona } from "../../shared/types/catalog";
import { useCopy, usePreferences } from "../_hooks/use-preferences";
import styles from "./top-bar.module.css";

type TTopBarProps = { personas: TPersona[] };

const LOCALES: ReadonlyArray<TLocale> = [LOCALE.EN, LOCALE.ID];
const PERSONA_FIELD = "persona-select";

export const TopBar: FC<TTopBarProps> = (props): ReactElement => {
	const copy = useCopy(APP_MESSAGE);
	const preferences = usePreferences();
	const current = A.find(props.personas, (persona: TPersona): boolean => persona.id === preferences.persona);
	const isIndonesian = preferences.locale === LOCALE.ID;
	const onPersona = (event: ChangeEvent<HTMLSelectElement>): void =>
		preferences.setPersona(event.target.value);
	return (
		<div className={styles.bar}>
			<label className={styles.persona} htmlFor={PERSONA_FIELD}>
				<span className={styles.label}>{copy.PERSONA_LABEL}</span>
				<select id={PERSONA_FIELD} className={styles.select} value={preferences.persona} onChange={onPersona}>
					{A.map(
						props.personas,
						(persona: TPersona): ReactElement => (
							<option key={persona.id} value={persona.id}>
								{isIndonesian ? persona.name_id : persona.name_en}
							</option>
						),
					)}
				</select>
			</label>
			{current ? (
				<span className={styles.scope} title={isIndonesian ? current.description_id : current.description_en}>
					{current.scope || copy.SCOPE_ALL}
				</span>
			) : null}
			<fieldset className={styles.languages} aria-label={copy.LANGUAGE_LABEL}>
				{A.map(
					LOCALES,
					(locale: TLocale): ReactElement => (
						<button
							key={locale}
							type="button"
							className={locale === preferences.locale ? `${styles.language} ${styles.on}` : styles.language}
							aria-pressed={locale === preferences.locale}
							onClick={(): void => preferences.setLocale(locale)}
						>
							{locale === LOCALE.EN ? copy.LANGUAGE_EN : copy.LANGUAGE_ID}
						</button>
					),
				)}
			</fieldset>
		</div>
	);
};
