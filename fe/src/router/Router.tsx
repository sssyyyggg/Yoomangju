import { createBrowserRouter } from "react-router-dom";
import { lazy, Suspense } from "react";

const NotFoundPage = lazy(() => import("@/pages/NotFoundPage"));

// 페이지 로딩 시 띄워줄 fallback UI
const LoadingFallback = () => null;

export const router = createBrowserRouter([
  {
    path: "/",
    element: (
      <Suspense fallback={<LoadingFallback />}>
        <div>Start Project</div>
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
