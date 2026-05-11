import { useEffect, useState } from "react";

export function useResponsiveChatSidebar(setSidebarOpen: (isOpen: boolean) => void) {
  const [isTabletOrBelow, setIsTabletOrBelow] = useState(false);

  useEffect(() => {
    const mediaQuery = window.matchMedia("(max-width: 1024px)");

    const syncLayout = (matches: boolean) => {
      setIsTabletOrBelow(matches);
      setSidebarOpen(!matches);
    };

    syncLayout(mediaQuery.matches);

    const handleChange = (event: MediaQueryListEvent) => {
      syncLayout(event.matches);
    };

    mediaQuery.addEventListener("change", handleChange);

    return () => {
      mediaQuery.removeEventListener("change", handleChange);
    };
  }, [setSidebarOpen]);

  return isTabletOrBelow;
}
