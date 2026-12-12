import { useEffect } from "react";

const SIZE_CLASSES = { sm: "max-w-sm", md: "max-w-md", lg: "max-w-2xl" };

// ── Modal ─────────────────────────────────────────────────────────────────────
// Esqueleto compartido overlay + caja centrada/bottom-sheet + max-h-[90vh].
// Usar junto a ModalHeader/ModalBody/ModalFooter para que el botón de acción
// principal nunca quede oculto por el scroll.
export default function Modal({
  onClose,
  cerrableConBackdrop = true,
  size = "sm",
  stacked = false,
  className = "",
  dataTestId,
  children,
}) {
  const sizeClass = SIZE_CLASSES[size] ?? SIZE_CLASSES.sm;

  useEffect(() => {
    const alPresionar = (e) => {
      if (e.key === "Escape") onClose();
    };
    document.addEventListener("keydown", alPresionar);
    return () => document.removeEventListener("keydown", alPresionar);
  }, [onClose]);

  return (
    <div
      data-testid={dataTestId}
      className={`fixed inset-0 ${stacked ? "z-[60]" : "z-50"} flex items-end sm:items-center justify-center bg-black/40 p-4`}
      onClick={(e) => {
        if (cerrableConBackdrop && e.target === e.currentTarget) onClose();
      }}
    >
      <div role="dialog" aria-modal="true" className={`bg-white rounded-t-2xl sm:rounded-xl shadow-xl w-full ${sizeClass} max-h-[90vh] flex flex-col ${className}`}>
        {children}
      </div>
    </div>
  );
}

export function ModalHeader({ className = "", children }) {
  return (
    <div className={`flex items-center justify-between px-5 py-4 border-b border-gray-100 shrink-0 ${className}`}>
      {children}
    </div>
  );
}

export function ModalBody({ className = "", children }) {
  return (
    <div className={`px-5 py-4 space-y-4 overflow-y-auto flex-1 ${className}`}>
      {children}
    </div>
  );
}

export function ModalFooter({ className = "", children }) {
  return (
    <div className={`flex gap-3 px-5 pb-5 pt-3 border-t border-gray-100 shrink-0 ${className}`}>
      {children}
    </div>
  );
}
