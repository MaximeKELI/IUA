import { getTranslations, setRequestLocale } from "next-intl/server";
import { PublicPage } from "@/components/PublicPage";
import { Link } from "@/i18n/navigation";
import { catalogApiBase } from "@/lib/catalogApi";
import { buildPageMetadata } from "@/lib/intl/seo";
import type { AppLocale } from "@/i18n/routing";

type CatalogProgram = {
  slug: string;
  name: string;
  code: string;
  degree_label: string;
  faculty_name: string;
  keywords: string;
  entry_level: string;
  duration_years: number;
  sector: string;
};

async function fetchCatalog(): Promise<CatalogProgram[]> {
  try {
    const res = await fetch(`${catalogApiBase()}/catalog/programs/`, {
      next: { revalidate: 60 },
      headers: { Accept: "application/json" },
    });
    if (!res.ok) return [];
    return (await res.json()) as CatalogProgram[];
  } catch {
    return [];
  }
}

export async function generateMetadata({ params }: { params: Promise<{ locale: string }> }) {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "programs" });
  return buildPageMetadata({
    locale: locale as AppLocale,
    title: t("title"),
    description: t("lead"),
    path: "/formations",
  });
}

export default async function FormationsPage({
  params,
}: {
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations("programs");
  const tc = await getTranslations("common");
  const programs = await fetchCatalog();

  return (
    <PublicPage eyebrow={t("eyebrow")} title={t("title")} lead={t("lead")}>
      <p className="mb-8 text-sm text-iua-cyan">{t("seoKeywords")}</p>
      {programs.length === 0 ? (
        <p className="rounded-xl bg-white p-6 text-sm text-iua-muted shadow-soft">
          Aucune formation publiée pour le moment. Les administrateurs peuvent publier des fiches
          depuis le portail.
        </p>
      ) : (
        <div className="space-y-4">
          {programs.map((p) => (
            <article
              key={p.slug}
              className="flex flex-col gap-4 rounded-xl bg-white p-6 shadow-soft sm:flex-row sm:items-center sm:justify-between"
            >
              <div>
                <p className="text-xs uppercase tracking-[0.16em] text-iua-cyan">{p.degree_label}</p>
                <h2 className="mt-1 font-display text-2xl text-iua-navy">{p.name}</h2>
                <p className="mt-1 text-sm text-iua-muted">{p.faculty_name}</p>
                <p className="mt-2 text-xs text-iua-muted">
                  {[p.entry_level && `Entrée ${p.entry_level}`, p.duration_years && `${p.duration_years} an(s)`, p.sector, p.keywords]
                    .filter(Boolean)
                    .join(" · ")}
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                <Link
                  href={`/formations/${p.slug}`}
                  className="inline-flex rounded-md border border-iua-navy/15 px-4 py-2.5 text-sm font-semibold text-iua-navy"
                >
                  Voir la fiche
                </Link>
                <Link
                  href="/admissions"
                  className="inline-flex rounded-md bg-iua-sun px-4 py-2.5 text-sm font-semibold text-iua-navy"
                >
                  {tc("apply")}
                </Link>
              </div>
            </article>
          ))}
        </div>
      )}
    </PublicPage>
  );
}
