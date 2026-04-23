import { createBrowserRouter } from "react-router-dom";
import { lazy, Suspense } from "react";

const NotFoundPage = lazy(() => import("@/pages/NotFoundPage"));
const ComponentTestPage = lazy(() => import("@/pages/ComponentTestPage"));
const LoginPage = lazy(() => import("@/pages/LoginPage"));
const SignupPage = lazy(() => import("@/pages/SignupPage"));

// 페이지 로딩 시 띄워줄 fallback UI
const LoadingFallback = () => null;

export const router = createBrowserRouter([
  {
    path: "/",
    element: (
      <Suspense fallback={<LoadingFallback />}>
        <div className="font-gowun">Start Project</div>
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
