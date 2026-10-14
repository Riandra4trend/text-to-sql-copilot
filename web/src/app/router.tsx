import { type ComponentType, lazy, type ReactElement, Suspense } from "react";
import { createBrowserRouter, type RouteObject } from "react-router-dom";
import { ROUTE } from "../shared/routes";
import { AppShell } from "./_components/app-shell";
import { RouteError } from "./_components/route-error";

type TPageModule = { default: ComponentType };

const WorkspacePage = lazy((): Promise<TPageModule> => import("../pages/workspace/workspace-page"));
const ModelPage = lazy((): Promise<TPageModule> => import("../pages/model/model-page"));
const GuardrailsPage = lazy((): Promise<TPageModule> => import("../pages/guardrails/guardrails-page"));
const EvaluationPage = lazy((): Promise<TPageModule> => import("../pages/evaluation/evaluation-page"));
const NotFoundPage = lazy((): Promise<TPageModule> => import("../pages/not-found/not-found-page"));

const page = (element: ReactElement): ReactElement => <Suspense fallback={null}>{element}</Suspense>;

export const ROUTES: RouteObject[] = [
	{
		path: ROUTE.WORKSPACE,
		element: <AppShell />,
		errorElement: <RouteError />,
		children: [
			{ index: true, element: page(<WorkspacePage />) },
			{ path: ROUTE.MODEL, element: page(<ModelPage />) },
			{ path: ROUTE.GUARDRAILS, element: page(<GuardrailsPage />) },
			{ path: ROUTE.EVALUATION, element: page(<EvaluationPage />) },
			{ path: ROUTE.ANY, element: page(<NotFoundPage />) },
		],
	},
];

export const router = createBrowserRouter(ROUTES);
