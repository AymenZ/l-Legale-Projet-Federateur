import { cx } from "@/lib/format";

/** Bandeau sombre des pages intérieures (rappel du style de l'accueil). */
export function PageHeader({
  eyebrow, title, children, image = "/images/hero-office.jpg", className,
}: { eyebrow?: string; title: string; children?: React.ReactNode; image?: string; className?: string }) {
  return (
    <section className={cx("hero-photo relative overflow-hidden pt-18", className)}
             style={{ backgroundImage: `linear-gradient(100deg, rgba(13,18,21,.96) 30%, rgba(13,18,21,.78) 65%, rgba(13,18,21,.55)), url(${image})` }}>
      <div className="mx-auto max-w-7xl px-5 py-12 sm:px-8 sm:py-16">
        {eyebrow && <p className="text-xs font-semibold uppercase tracking-[0.22em] text-gold-400">{eyebrow}</p>}
        <h1 className="mt-3 max-w-3xl font-serif text-4xl leading-tight text-white sm:text-5xl">{title}</h1>
        {children && <div className="mt-4 max-w-2xl text-[15px] leading-relaxed text-white/75">{children}</div>}
      </div>
    </section>
  );
}
