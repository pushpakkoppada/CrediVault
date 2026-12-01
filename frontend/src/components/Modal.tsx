import { useEffect, useRef, type ReactNode } from "react";
import { X } from "lucide-react";

export function Modal({ title, children, onClose, className, headerIcon }: {
  title: string; children: ReactNode; onClose: () => void; className?: string; headerIcon?: ReactNode;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const element = dialog.current!;
    const previous = document.activeElement;
    element.showModal();
    return () => {
      element.close();
      if (previous instanceof HTMLElement) previous.focus();
    };
  }, []);

  return (
    <dialog ref={dialog} className={className ? `modal ${className}` : "modal"} aria-labelledby="dialog-title"
      onCancel={event => { event.preventDefault(); onClose(); }}
      onClick={event => {
        const bounds = event.currentTarget.getBoundingClientRect();
        if (event.target === event.currentTarget && (event.clientX < bounds.left || event.clientX > bounds.right
          || event.clientY < bounds.top || event.clientY > bounds.bottom)) onClose();
      }}>
      <header className="modal-header"><h2 id="dialog-title">{headerIcon}{title}</h2>
        <button className="icon-button" onClick={onClose} aria-label="Close dialog"><X size={19} /></button>
      </header>
      {children}
    </dialog>
  );
}
