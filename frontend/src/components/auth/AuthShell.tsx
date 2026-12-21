/** Mise en page des écrans de connexion et d'inscription : photo à gauche, formulaire à droite. */
export function AuthShell({ title, subtitle, children }: { title: string; subtitle: string; children: React.ReactNode }) {
  return (
    <div className="grid min-h-screen lg:grid-cols-[1.05fr_1fr]">
      <aside className="hero-photo relative hidden lg:block"
             style={{ backgroundImage: "linear-gradient(180deg, rgba(13,18,21,.55), rgba(13,18,21,.92)), url(/images/hero-office.jpg)" }}>
        <div className="flex h-full flex-col justify-end p-14 pb-16">
          <p className="max-w-md font-serif text-4xl leading-tight text-white">
            « Chaque verdict cite sa source. Aucune règle n'est inventée. »
          </p>
          <p className="mt-4 text-sm text-white/60">Analyse fondée sur les 9 738 articles en vigueur du Code du travail.</p>
        </div>
      </aside>
      <section className="flex items-center justify-center bg-paper px-5 pb-16 pt-28 sm:px-10">
        <div className="w-full max-w-md animate-fade-in">
          <h1 className="font-serif text-4xl text-ink-900">{title}</h1>
          <p className="mt-2 text-ink-500">{subtitle}</p>
          <div className="mt-8">{children}</div>
        </div>
      </section>
    </div>
  );
}
