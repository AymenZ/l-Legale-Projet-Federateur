import { cx } from "@/lib/format";

const base =
  "w-full rounded-md border bg-white px-3.5 text-[15px] text-ink-900 placeholder:text-ink-400 " +
  "transition focus:outline-none focus:ring-2 disabled:bg-ink-100 disabled:text-ink-500";

function inputClass(error?: string) {
  return cx(base, error ? "border-red-400 focus:ring-red-300" : "border-ink-200 focus:border-gold-500 focus:ring-gold-200");
}

interface FieldProps {
  label: string;
  id: string;
  error?: string;
  hint?: React.ReactNode;
  className?: string;
}

export function TextField({
  label, id, error, hint, className, ...rest
}: FieldProps & React.InputHTMLAttributes<HTMLInputElement>) {
  return (
    <div className={className}>
      <label htmlFor={id} className="mb-1.5 block text-sm font-medium text-ink-700">{label}</label>
      <input id={id} aria-invalid={!!error} aria-describedby={error ? `${id}-error` : undefined}
             className={cx(inputClass(error), "h-11")} {...rest} />
      {error ? <p id={`${id}-error`} className="mt-1.5 text-xs font-medium text-red-700">{error}</p>
        : hint && <p className="mt-1.5 text-xs text-ink-500">{hint}</p>}
    </div>
  );
}

export function TextArea({
  label, id, error, hint, className, ...rest
}: FieldProps & React.TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return (
    <div className={className}>
      <label htmlFor={id} className="mb-1.5 block text-sm font-medium text-ink-700">{label}</label>
      <textarea id={id} aria-invalid={!!error} aria-describedby={error ? `${id}-error` : undefined}
                className={cx(inputClass(error), "py-3 leading-relaxed")} {...rest} />
      {error && <p id={`${id}-error`} className="mt-1.5 text-xs font-medium text-red-700">{error}</p>}
      {!error && hint && <div className="mt-1.5 text-xs text-ink-500">{hint}</div>}
    </div>
  );
}

export function Select({
  label, id, error, className, children, ...rest
}: FieldProps & React.SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <div className={className}>
      <label htmlFor={id} className="mb-1.5 block text-sm font-medium text-ink-700">{label}</label>
      <select id={id} className={cx(inputClass(error), "h-11")} {...rest}>{children}</select>
      {error && <p className="mt-1.5 text-xs font-medium text-red-700">{error}</p>}
    </div>
  );
}
