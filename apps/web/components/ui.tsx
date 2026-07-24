import { forwardRef, type InputHTMLAttributes, type PropsWithChildren, type TextareaHTMLAttributes } from "react";

export const buttonClass =
  "inline-flex items-center justify-center rounded-md bg-blue-700 px-4 py-2 text-sm font-semibold text-white shadow-sm transition hover:bg-blue-800 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-600 focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50";
export const secondaryButtonClass =
  "inline-flex items-center justify-center rounded-md border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-slate-800 hover:bg-slate-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-600 focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50";

export function Field({ label, error, children }: PropsWithChildren<{ label: string; error?: string }>) {
  return (
    <label className="grid gap-2 text-sm font-medium text-slate-800">
      {label}
      {children}
      {error ? <span className="text-xs font-normal text-red-700">{error}</span> : null}
    </label>
  );
}

export const Input = forwardRef<HTMLInputElement, InputHTMLAttributes<HTMLInputElement>>(
  function Input(props, ref) {
    return <input ref={ref} {...props} className={`rounded-md border border-slate-300 bg-white px-3 py-2 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-600 ${props.className ?? ""}`} />;
  },
);

export function Textarea(props: TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return <textarea {...props} className={`min-h-28 rounded-md border border-slate-300 bg-white px-3 py-2 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue-600 ${props.className ?? ""}`} />;
}

export function StatusBadge({ status }: { status: string }) {
  const palette = status === "READY" || status === "APPROVED" || status === "COMPLETE" || status === "READY FOR DEVELOPMENT"
    ? "bg-emerald-50 text-emerald-700"
    : status === "FAILED"
      ? "bg-red-50 text-red-700"
      : "bg-blue-50 text-blue-700";
  return <span role="status" className={`rounded-full px-2.5 py-1 text-xs font-semibold ${palette}`}>{status.replaceAll("_", " ")}</span>;
}
