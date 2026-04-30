import { createBrowserRouter } from "react-router-dom";
import { lazy, Suspense } from "react";

const MainPage = lazy(() => import("@/pages/main/MainPage"));
const NotFoundPage = lazy(() => import("@/pages/NotFoundPage"));
const ComponentTestPage = lazy(() => import("@/pages/ComponentTestPage"));
const LoginPage = lazy(() => import("@/pages/auth/LoginPage"));
const SignupPage = lazy(() => import("@/pages/auth/SignupPage"));
const BrewingJournalPage = lazy(() => import("@/pages/brewing-journal/BrewingJournalPage"));
const RecipesPage = lazy(() => import("@/pages/recipes/RecipesPage"));
const RecipeDetailPage = lazy(() => import("@/pages/recipes/RecipeDetailPage"));
const AiChatPage = lazy(() => import("@/pages/ai-chat/AiChatPage"));
const SimulationPage = lazy(() => import("@/pages/simulation/SimulationPage"));

const LoadingFallback = () => null;

export const router = createBrowserRouter([
  {
    path: "/",
    element: (
      <Suspense fallback={<LoadingFallback />}>
        <MainPage />
      </Suspense>
    ),
  },
  {
    path: "/dev/components",
    element: (
      <Suspense fallback={<LoadingFallback />}>
        <ComponentTestPage />
      </Suspense>
    ),
  },
  {
    path: "/login",
    element: (
      <Suspense fallback={<LoadingFallback />}>
        <LoginPage />
      </Suspense>
    ),
  },
  {
    path: "/signup",
    element: (
      <Suspense fallback={<LoadingFallback />}>
        <SignupPage />
      </Suspense>
    ),
  },
  {
    path: "/brewing-journal",
    element: (
      <Suspense fallback={<LoadingFallback />}>
        <BrewingJournalPage />
      </Suspense>
    ),
  },
  {
    path: "/chatbot",
    element: (
      <Suspense fallback={<LoadingFallback />}>
        <AiChatPage />
      </Suspense>
    ),
  },
  {
    path: "/recipes",
    element: (
      <Suspense fallback={<LoadingFallback />}>
        <RecipesPage />
      </Suspense>
    ),
  },
  {
    path: "/recipes/:recipeId",
    element: (
      <Suspense fallback={<LoadingFallback />}>
        <RecipeDetailPage />
      </Suspense>
    ),
  },
  {
    path: "/simulation",
    element: (
      <Suspense fallback={<LoadingFallback />}>
        <SimulationPage />
      </Suspense>
    ),
  },
  {
    path: "/mypage",
    element: (
      <div style={{ padding: "80px", textAlign: "center", color: "#6b5a47", fontSize: "18px" }}>
        마이페이지 준비 중입니다.
      </div>
    ),
  },
  {
    path: "*",
    element: (
      <Suspense fallback={<LoadingFallback />}>
        <NotFoundPage />
      </Suspense>
    ),
  },
]);
