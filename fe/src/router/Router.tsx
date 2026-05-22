import { lazy, Suspense, type ReactNode } from "react";
import { createBrowserRouter } from "react-router-dom";

import ProtectedRoute from "@/features/auth/components/ProtectedRoute";

const MainPage = lazy(() => import("@/pages/main/MainPage"));
const NotFoundPage = lazy(() => import("@/pages/NotFoundPage"));

const LoginPage = lazy(() => import("@/pages/auth/LoginPage"));
const SignupPage = lazy(() => import("@/pages/auth/SignupPage"));
const FindPasswordPage = lazy(() => import("@/pages/auth/FindPasswordPage"));
const MyPage = lazy(() => import("@/pages/mypage/MyPage"));
const BrewingJournalPage = lazy(() => import("@/pages/brewing-journal/BrewingJournalPage"));
const RecipesPage = lazy(() => import("@/pages/recipes/RecipesPage"));
const RecipeDetailPage = lazy(() => import("@/pages/recipes/RecipeDetailPage"));
const AiChatPage = lazy(() => import("@/pages/ai-chat/AiChatPage"));
const SimulationPage = lazy(() => import("@/pages/simulation/SimulationPage"));

const LoadingFallback = () => null;

const withSuspense = (element: ReactNode) => (
  <Suspense fallback={<LoadingFallback />}>{element}</Suspense>
);

const withProtectedSuspense = (element: ReactNode) => (
  <ProtectedRoute>{withSuspense(element)}</ProtectedRoute>
);

export const router = createBrowserRouter([
  {
    path: "/",
    element: withSuspense(<MainPage />),
  },

  {
    path: "/login",
    element: withSuspense(<LoginPage />),
  },
  {
    path: "/signup",
    element: withSuspense(<SignupPage />),
  },
  {
    path: "/find-password",
    element: withSuspense(<FindPasswordPage />),
  },
  {
    path: "/brewing-journal",
    element: withProtectedSuspense(<BrewingJournalPage />),
  },
  {
    path: "/chatbot",
    element: withProtectedSuspense(<AiChatPage />),
  },
  {
    path: "/chatbot/:sessionId",
    element: (
      <Suspense fallback={<LoadingFallback />}>
        <AiChatPage />
      </Suspense>
    ),
  },
  {
    path: "/recipes",
    element: withProtectedSuspense(<RecipesPage />),
  },
  {
    path: "/recipes/:recipeId",
    element: withProtectedSuspense(<RecipeDetailPage />),
  },
  {
    path: "/simulation",
    element: withProtectedSuspense(<SimulationPage />),
  },
  {
    path: "/mypage",
    element: withProtectedSuspense(<MyPage />),
  },
  {
    path: "*",
    element: withSuspense(<NotFoundPage />),
  },
]);
