import { AnimatePresence, motion } from "framer-motion";
import React, { createContext, useCallback, useContext, useRef, useState } from "react";

type ToastType = "error" | "success" | "info";

type ToastOptions = {
  onClick?: () => void;
};

interface ToastItem {
  id: number;
  type: ToastType;
  message: string;
  onClick?: () => void;
}

interface ToastContextValue {
  showToast: (message: string, type?: ToastType, options?: ToastOptions) => void;
}

const ToastContext = createContext<ToastContextValue>({ showToast: () => {} });

export const useToast = () => useContext(ToastContext);

const TOAST_DURATION = 3500;

const ICONS: Record<ToastType, string> = {
  error: "!",
  success: "✓",
  info: "i",
};

const BG_COLORS: Record<ToastType, string> = {
  error: "rgba(220, 53, 69, 0.95)",
  success: "rgba(40, 167, 69, 0.95)",
  info: "rgba(49, 130, 246, 0.95)",
};

export const ToastProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [toasts, setToasts] = useState<ToastItem[]>([]);
  const idRef = useRef(0);

  const dismiss = useCallback((id: number) => {
    setToasts((prev) => prev.filter((toast) => toast.id !== id));
  }, []);

  const showToast = useCallback((message: string, type: ToastType = "error", options?: ToastOptions) => {
    const id = ++idRef.current;
    setToasts((prev) => [...prev, { id, type, message, onClick: options?.onClick }]);
    window.setTimeout(() => dismiss(id), TOAST_DURATION);
  }, [dismiss]);

  const handleToastClick = useCallback(
    (toast: ToastItem) => {
      toast.onClick?.();
      dismiss(toast.id);
    },
    [dismiss]
  );

  return (
    <ToastContext.Provider value={{ showToast }}>
      {children}

      <div className="pointer-events-none fixed left-1/2 top-5 z-[99999] flex w-[400px] max-w-[90vw] -translate-x-1/2 flex-col gap-2">
        <AnimatePresence>
          {toasts.map((toast) => (
            <motion.button
              key={toast.id}
              type="button"
              initial={{ opacity: 0, y: -30, scale: 0.95 }}
              animate={{ opacity: 1, y: 0, scale: 1 }}
              exit={{ opacity: 0, y: -20, scale: 0.95 }}
              transition={{ duration: 0.25, ease: "easeOut" }}
              onClick={() => handleToastClick(toast)}
              className="pointer-events-auto flex cursor-pointer items-center gap-[10px] rounded-[14px] px-5 py-[14px] text-left text-[0.9rem] font-semibold text-white shadow-[0_8px_24px_rgba(0,0,0,0.2)]"
              style={{
                background: BG_COLORS[toast.type],
                backdropFilter: "blur(10px)",
              }}
            >
              <span className="grid size-5 place-items-center rounded-full border border-white/50 text-[0.8em]">
                {ICONS[toast.type]}
              </span>
              <span className="flex-1 leading-[1.4]">{toast.message}</span>
              <span className="text-[0.8em] opacity-70">{toast.onClick ? "열기" : "닫기"}</span>
            </motion.button>
          ))}
        </AnimatePresence>
      </div>
    </ToastContext.Provider>
  );
};
