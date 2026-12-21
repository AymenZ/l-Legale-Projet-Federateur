import Link from "next/link";

export function Footer() {
  return (
    <footer className="bg-ink-950 text-white/70">
      <div className="mx-auto grid max-w-7xl gap-10 px-5 py-14 sm:px-8 md:grid-cols-[2fr_1fr_1fr]">
        <div>
          <p className="font-serif text-2xl text-white">i-légale<sup className="ml-0.5 text-xs">®</sup></p>
          <p className="mt-3 max-w-sm text-sm leading-relaxed">
            Vérification de la conformité des contrats de travail au droit français, clause par clause,
            avec les articles du Code du travail à l'appui.
          </p>
        </div>
        <div>
          <p className="text-xs font-semibold uppercase tracking-widest text-gold-400">Produit</p>
          <ul className="mt-4 space-y-2.5 text-sm">
            <li><Link href="/analyse" className="hover:text-white">Analyser un contrat</Link></li>
            <li><Link href="/#fonctionnement" className="hover:text-white">Fonctionnement</Link></li>
            <li><Link href="/inscription" className="hover:text-white">Créer un compte</Link></li>
          </ul>
        </div>
        <div>
          <p className="text-xs font-semibold uppercase tracking-widest text-gold-400">Sources</p>
          <ul className="mt-4 space-y-2.5 text-sm">
            <li>Code du travail (DILA, Légifrance)</li>
            <li>Articles en vigueur uniquement</li>
          </ul>
        </div>
      </div>
      <div className="border-t border-white/10">
        <p className="mx-auto max-w-7xl px-5 py-5 text-xs text-white/50 sm:px-8">
          Information juridique non contractuelle : elle ne remplace pas l'avis d'un professionnel du droit.
          Projet Fédérateur — ISIL 3-1.
        </p>
      </div>
    </footer>
  );
}
