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

// 페이지 로딩 시 띄워줄 fallback UI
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
  // 🧪 컴포넌트 테스트 플레이그라운드 (개발용)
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
  // 🚧 미구현 페이지 - 백엔드 연동 후 실제 페이지로 교체 예정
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
      <div style={{ padding: "80px", textAlign: "center", color: "#6b5a47", fontSize: "18px" }}>
        🧬 발효 시뮬레이션 페이지 (준비 중)
      </div>
    ),
  },
  {
    path: "/mypage",
    element: (
      <div style={{ padding: "80px", textAlign: "center", color: "#6b5a47", fontSize: "18px" }}>
        👤 마이페이지 (준비 중)
      </div>
    ),
  },
  // 위의 경로들에 해당하지 않는 이상한 주소로 접속했을 때 404 페이지로 연결
  {
    path: "*",
    element: (
      <Suspense fallback={<LoadingFallback />}>
        <NotFoundPage />
      </Suspense>
    ),
  },
]);
