import { useEffect, useId, useRef, useState } from 'react';
import { exportLinks } from '../api/client';

interface ExportMenuProps {
  /** Ids from exportLinks that are known to be missing, with the reason. */
  unavailable: Record<string, string>;
}

/** Download menu. Every entry is a plain link to /api/export/... */
export function ExportMenu({ unavailable }: ExportMenuProps) {
  const [open, setOpen] = useState(false);
  const rootRef = useRef<HTMLDivElement>(null);
  const buttonRef = useRef<HTMLButtonElement>(null);
  const menuId = useId();

  useEffect(() => {
    if (!open) return;
    const onPointer = (e: PointerEvent) => {
      if (rootRef.current && !rootRef.current.contains(e.target as Node)) setOpen(false);
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setOpen(false);
        buttonRef.current?.focus();
      }
    };
    document.addEventListener('pointerdown', onPointer);
    document.addEventListener('keydown', onKey);
    return () => {
      document.removeEventListener('pointerdown', onPointer);
      document.removeEventListener('keydown', onKey);
    };
  }, [open]);

  return (
    <div className="export" ref={rootRef}>
      <button
        ref={buttonRef}
        type="button"
        className="btn"
        aria-expanded={open}
        aria-controls={menuId}
        onClick={() => setOpen((o) => !o)}
      >
        Export <span aria-hidden="true">{open ? '\u25b4' : '\u25be'}</span>
      </button>
      {open && (
        <ul id={menuId} className="export-menu" aria-label="Downloads">
          {exportLinks().map((link) => {
            const reason = unavailable[link.id];
            return (
              <li key={link.id}>
                {reason ? (
                  <span className="export-item is-off" aria-disabled="true">
                    {link.label}
                    <span className="export-note">{reason}</span>
                  </span>
                ) : (
                  <a className="export-item" href={link.href} download={link.filename} onClick={() => setOpen(false)}>
                    {link.label}
                  </a>
                )}
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
