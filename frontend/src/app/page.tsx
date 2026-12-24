"use client";

import {
  ArrowRight, BookOpenCheck, FileSearch, FileText, Gavel, Lock, Scale, ShieldCheck, Sparkles, UsersRound,
} from "lucide-react";

import { ButtonLink } from "@/components/ui/Button";
import { useAuth } from "@/context/AuthContext";

const STEPS = [
  { icon: FileText, title: "Déposez le contrat", text: "PDF, Word ou texte collé. Le document est découpé automatiquement en clauses." },
  { icon: FileSearch, title: "Recherche des articles", text: "Pour chaque clause, les articles du Code du travail en vigueur les plus pertinents sont retrouvés parmi 9 738." },
  { icon: Gavel, title: "Verdict sourcé", text: "Conforme, non conforme ou à vérifier : chaque verdict cite la règle mot pour mot, et propose une correction." },
];

const FEATURES = [
  { icon: BookOpenCheck, title: "Jamais de source inventée", text: "Un article cité doit figurer dans les textes retrouvés, et la règle invoquée doit y apparaître mot pour mot. Sinon, la clause passe « à vérifier »." },
  { icon: Sparkles, title: "Raisonnement visible", text: "Pour chaque clause : la règle applicable, ce que prévoit le contrat, puis la comparaison. Vous voyez pourquoi, pas seulement quoi." },
  { icon: UsersRound, title: "Un juriste quand il le faut", text: "Clause à risque élevé ? Partagez l'analyse avec un juriste de l'annuaire : il la relit et l'annote." },
  { icon: Lock, title: "Vos documents restent privés", text: "Analyse exécutée sur nos serveurs, sans service tiers. Vous pouvez supprimer vos contrats et votre compte à tout moment." },
];

export default function HomePage() {
  const { user } = useAuth();
  const primaryHref = user ? "/analyse" : "/inscription";

  return (
    <>
      {/* ------------------------------------------------------------------ Héros */}
      <section className="relative min-h-[100svh] overflow-hidden bg-[#1f1f21]">
        {/* Photo dans la moitié droite (le sujet reste à côté du texte, quelle que soit la largeur), fondu vers la gauche. */}
        <div className="hero-photo absolute inset-y-0 right-0 w-full md:w-[68%]" aria-hidden="true"
             style={{ backgroundImage: "url(/images/hero-lawyer.jpg)", backgroundPosition: "45% center", backgroundColor: "#1f1f21" }} />
        <div className="absolute inset-0" aria-hidden="true"
             style={{ background: "linear-gradient(90deg, rgba(20,22,24,1) 0%, rgba(20,22,24,.96) 32%, rgba(20,22,24,.55) 55%, rgba(20,22,24,.05) 80%)" }} />
        <div className="absolute inset-0 md:hidden" aria-hidden="true" style={{ background: "rgba(20,22,24,.55)" }} />
        <div className="relative mx-auto flex min-h-[100svh] max-w-7xl flex-col justify-between px-5 pb-12 pt-36 sm:px-8 lg:pt-44">
          <div className="max-w-2xl animate-fade-in">
            <p className="text-xs font-semibold uppercase tracking-[0.25em] text-gold-400">Droit du travail français</p>
            <h1 className="mt-5 font-serif text-5xl leading-[1.05] text-white sm:text-6xl lg:text-7xl">
              Chaque clause, vérifiée par la loi.
            </h1>
            <p className="mt-6 max-w-xl text-lg leading-relaxed text-white/80">
              I-Légale analyse votre contrat de travail clause par clause et vous dit ce qui est conforme,
              ce qui ne l'est pas, et ce qu'il faut vérifier, avec les articles du Code du travail à l'appui.
            </p>
            <div className="mt-9 flex flex-wrap gap-4">
              <ButtonLink href={primaryHref} variant="light" size="lg">Analyser un contrat</ButtonLink>
              <ButtonLink href="/#fonctionnement" variant="outlineLight" size="lg">Comment ça marche</ButtonLink>
            </div>
          </div>

          <div className="mt-16 grid items-end gap-6 lg:grid-cols-[auto_1fr_auto]">
            <div className="hidden h-36 w-60 overflow-hidden rounded-lg border border-white/10 sm:block hero-photo"
                 style={{ backgroundImage: "linear-gradient(rgba(13,18,21,.15), rgba(13,18,21,.35)), url(/images/meeting.jpg)" }}
                 aria-hidden="true" />
            <div className="grid gap-6 sm:grid-cols-2 lg:max-w-xl lg:pl-4">
              <div className="lg:border-r lg:border-white/15 lg:pr-6">
                <ShieldCheck className="h-7 w-7 text-white" aria-hidden="true" />
                <p className="mt-3 text-lg font-semibold text-white">Sources vérifiées</p>
                <p className="mt-1 text-sm text-white/65">Chaque verdict cite son article.</p>
              </div>
              <div>
                <Scale className="h-7 w-7 text-white" aria-hidden="true" />
                <p className="mt-3 text-lg font-semibold text-white">Clause par clause</p>
                <p className="mt-1 text-sm text-white/65">Un avis lisible, sans jargon.</p>
              </div>
            </div>
            <div className="w-full max-w-sm rounded-xl bg-white p-6 shadow-2xl">
              <div className="flex items-baseline gap-3">
                <span className="font-serif text-4xl text-ink-900">9 738</span>
                <span className="text-sm text-ink-500">articles en vigueur</span>
              </div>
              <div className="my-4 h-px bg-ink-100" />
              <p className="text-[15px] font-medium leading-snug text-ink-800">
                Le Code du travail entier, interrogé pour chaque clause de votre contrat.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* ------------------------------------------------------------------ Fonctionnement */}
      <section id="fonctionnement" className="scroll-mt-20 bg-paper py-24">
        <div className="mx-auto max-w-7xl px-5 sm:px-8">
          <div className="max-w-2xl">
            <p className="text-xs font-semibold uppercase tracking-[0.22em] text-gold-600">Fonctionnement</p>
            <h2 className="mt-3 font-serif text-4xl leading-tight text-ink-900 sm:text-5xl">
              De votre contrat à un rapport sourcé, en trois étapes.
            </h2>
          </div>
          <ol className="mt-14 grid gap-6 md:grid-cols-3">
            {STEPS.map((s, i) => (
              <li key={s.title} className="relative rounded-xl border border-ink-200/80 bg-white p-7">
                <span className="absolute right-6 top-5 font-serif text-5xl text-gold-200">{i + 1}</span>
                <s.icon className="h-8 w-8 text-gold-600" aria-hidden="true" />
                <h3 className="mt-5 font-serif text-2xl text-ink-900">{s.title}</h3>
                <p className="mt-2 leading-relaxed text-ink-600">{s.text}</p>
              </li>
            ))}
          </ol>
        </div>
      </section>

      {/* ------------------------------------------------------------------ Bandeau photo */}
      <section className="hero-photo relative"
               style={{ backgroundImage: "linear-gradient(90deg, rgba(13,18,21,.94) 0%, rgba(13,18,21,.78) 50%, rgba(13,18,21,.4)), url(/images/hero-office.jpg)" }}>
        <div className="mx-auto max-w-7xl px-5 py-28 sm:px-8">
          <h2 className="max-w-2xl font-serif text-4xl leading-tight text-white sm:text-6xl">
            Un pré-audit précis, avant de signer.
          </h2>
          <p className="mt-5 max-w-xl text-white/75">
            Salariés, dirigeants de TPE, juristes : repérez en quelques minutes la période d'essai trop longue,
            la durée du travail excessive ou la clause qui mérite un avis professionnel.
          </p>
          <ButtonLink href={primaryHref} variant="outlineLight" size="lg" className="mt-9">
            Commencer <ArrowRight className="h-4 w-4" />
          </ButtonLink>
        </div>
      </section>

      {/* ------------------------------------------------------------------ Atouts */}
      <section className="bg-white py-24">
        <div className="mx-auto max-w-7xl px-5 sm:px-8">
          <div className="grid gap-12 lg:grid-cols-[1fr_1.4fr]">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.22em] text-gold-600">Pourquoi I-Légale</p>
              <h2 className="mt-3 font-serif text-4xl leading-tight text-ink-900 sm:text-5xl">
                Une IA qui montre ses sources.
              </h2>
              <p className="mt-5 leading-relaxed text-ink-600">
                Un modèle de langage seul peut inventer un article ou citer une règle abrogée. I-Légale
                ancre chaque verdict sur le texte en vigueur et le vérifie avant de vous le montrer.
              </p>
            </div>
            <div className="grid gap-5 sm:grid-cols-2">
              {FEATURES.map((f) => (
                <div key={f.title} className="rounded-xl border border-ink-200/80 bg-paper p-6">
                  <f.icon className="h-6 w-6 text-gold-600" aria-hidden="true" />
                  <h3 className="mt-4 text-lg font-semibold text-ink-900">{f.title}</h3>
                  <p className="mt-2 text-sm leading-relaxed text-ink-600">{f.text}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* ------------------------------------------------------------------ Pour qui */}
      <section className="bg-paper py-24">
        <div className="mx-auto grid max-w-7xl gap-6 px-5 sm:px-8 md:grid-cols-2">
          <div className="rounded-xl bg-ink-900 p-9 text-white">
            <p className="text-xs font-semibold uppercase tracking-[0.22em] text-gold-400">Salariés et employeurs</p>
            <h3 className="mt-3 font-serif text-3xl">Comprendre son contrat</h3>
            <p className="mt-3 text-white/70">Des explications simples, un niveau de risque par clause, et un juriste de l'annuaire si nécessaire.</p>
            <ButtonLink href="/inscription" variant="light" className="mt-7">Créer un compte client</ButtonLink>
          </div>
          <div className="rounded-xl border border-ink-200 bg-white p-9">
            <p className="text-xs font-semibold uppercase tracking-[0.22em] text-gold-600">Juristes</p>
            <h3 className="mt-3 font-serif text-3xl text-ink-900">Gagner du temps sur le pré-audit</h3>
            <p className="mt-3 text-ink-600">Une analyse détaillée et sourcée, les analyses que vos clients partagent avec vous, et vos annotations clause par clause.</p>
            <ButtonLink href="/inscription?role=juriste" variant="dark" className="mt-7">Rejoindre comme juriste</ButtonLink>
          </div>
        </div>
      </section>
    </>
  );
}
