export const PUBLIC_PATHS = ["/", "/login", "/signup", "/find-password"] as const;

export function isPublicPath(pathname: string): boolean {
  return PUBLIC_PATHS.some((path) => pathname === path);
}
