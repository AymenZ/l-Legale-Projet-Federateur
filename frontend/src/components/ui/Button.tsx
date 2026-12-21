import Link from "next/link";

import { cx } from "@/lib/format";
import { Spinner } from "./Spinner";

type Variant = "light" | "outlineLight" | "dark" | "outline" | "gold" | "ghost" | "danger";
type Size = "sm" | "md" | "lg";

const VARIANTS: Record<Variant, string> = {
  light: "bg-white text-ink-900 hover:bg-paper shadow-sm",
  outlineLight: "border border-white/70 text-white hover:bg-white/10",
  dark: "bg-ink-900 text-white hover:bg-ink-700",
  outline: "border border-ink-300 text-ink-800 hover:border-ink-800 hover:bg-white",
  gold: "bg-gold-500 text-white hover:bg-gold-600",
  ghost: "text-ink-600 hover:text-ink-900 hover:bg-ink-100",
  danger: "bg-red-700 text-white hover:bg-red-800",
};
const SIZES: Record<Size, string> = {
  sm: "h-9 px-3.5 text-sm",
  md: "h-11 px-5 text-[15px]",
  lg: "h-13 px-7 text-base",
};

interface Common {
  variant?: Variant;
  size?: Size;
  className?: string;
  children: React.ReactNode;
}

export function buttonClass({ variant = "dark", size = "md", className }: Omit<Common, "children">) {
  return cx(
    "inline-flex items-center justify-center gap-2 rounded-md font-medium transition-all duration-200",
    "disabled:cursor-not-allowed disabled:opacity-55 active:scale-[0.98]",
    VARIANTS[variant], SIZES[size], className,
  );
}

export function Button({
  variant, size, className, children, loading, ...rest
}: Common & React.ButtonHTMLAttributes<HTMLButtonElement> & { loading?: boolean }) {
  return (
    <button className={buttonClass({ variant, size, className })} disabled={rest.disabled || loading} {...rest}>
      {loading && <Spinner className="h-4 w-4" />}
      {children}
    </button>
  );
}

export function ButtonLink({ href, variant, size, className, children }: Common & { href: string }) {
  return (
    <Link href={href} className={buttonClass({ variant, size, className })}>
      {children}
    </Link>
  );
}
