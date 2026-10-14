import { type RefObject, useLayoutEffect, useRef, useState } from "react";

export const DEFAULT_CHART_WIDTH = 640;

export const useWidth = <T extends HTMLElement>(
	fallback = DEFAULT_CHART_WIDTH,
): [RefObject<T | null>, number] => {
	const ref = useRef<T | null>(null);
	const [width, setWidth] = useState<number>(fallback);
	useLayoutEffect((): (() => void) | undefined => {
		const element = ref.current;
		if (!element || typeof ResizeObserver === "undefined") {
			return undefined;
		}
		const observer = new ResizeObserver((entries: ResizeObserverEntry[]): void => {
			const measured = entries[0]?.contentRect.width;
			if (measured) {
				setWidth(Math.round(measured));
			}
		});
		observer.observe(element);
		return (): void => observer.disconnect();
	}, []);
	return [ref, width];
};
