import type { PropsWithChildren } from "react";
import { Navigate, useLocation } from "react-router-dom";

import { useAuthUser } from "@/features/auth/hooks";

const ProtectedRoute = ({ children }: PropsWithChildren) => {
  const location = useLocation();
  const { data: user, isError, isLoading } = useAuthUser({ alwaysRefetch: true });

  if (isLoading) {
    return null;
  }

  if (isError || !user) {
    return <Navigate to="/login" replace state={{ from: location }} />;
  }

  return children;
};

export default ProtectedRoute;
