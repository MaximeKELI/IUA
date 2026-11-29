import { getTranslations, setRequestLocale } from "next-intl/server";
import { notFound } from "next/navigation";
import { PublicPage } from "@/components/PublicPage";
import { Link } from "@/i18n/navigation";
import { catalogApiBase } from "@/lib/catalogApi";
import { buildPageMetadata } from "@/lib/intl/seo";
import type { AppLocale } from "@/i18n/routing";

type Unit = {
  code: string;
  name: string;
  credits: string;
  semester: number;
  subjects: { code: string; name: string; hours: number; coefficient: string }[];
};

type Detail = {
  slug: string;
  name: string;
  code: string;
  degree_label: string;
  faculty_name: string;
  duration_years: number;
  entry_level: string;
  study_modes: string;
  internship_required: boolean;
  campus_location: string;
  sector: string;
  keywords: string;
  presentation: string;
  description: string;
  admission_conditions: string;
  careers: string;
  contact_info: string;
  director_name: string;
  course_units: Unit[];
};

async function fetchDetail(slug: string): Promise<Detail | null> {
  try {
    const res = await fetch(`${catalogApiBase()}/catalog/programs/${encodeURIComponent(slug)}/`, {
      next: { revalidate: 60 },
      headers: { Accept: "application/json" },
    });
    if (!res.ok) return null;
    return (await res.json()) as Detail;
  } catch {
    return null;
  }
}

export async function generateMetadata({
  params,
}: {
  params: Promise<{ locale: string; slug: string }>;
}) {
  const { locale, slug } = await params;
  const detail = await fetchDetail(slug);
  const t = await getTranslations({ locale, namespace: "programs" });
  return buildPageMetadata({
    locale: locale as AppLocale,
    title: detail?.name || t("title"),
    description: detail?.presentation || detail?.description || t("lead"),
    path: `/formations/${slug}`,
  });
}

export default async function FormationDetailPage({
  params,
}: {
  params: Promise<{ locale: string; slug: string }>;
}) {
  const { locale, slug } = await params;
  setRequestLocale(locale);
  const tc = await getTranslations("common");
  const detail = await fetchDetail(slug);
  if (!detail) notFound();

  const pdfHref = `/api/v1/catalog/programs/${encodeURIComponent(slug)}/brochure.pdf`;
  const body = detail.presentation || detail.description;

  return (
    <PublicPage eyebrow={detail.degree_label} title={detail.name} lead={detail.faculty_name}>
      <div className="mb-8 flex flex-wrap gap-3">
        <a
          href={pdfHref}
          className="inline-flex rounded-md bg-iua-navy px-5 py-3 text-sm font-semibold text-white"
        >
          Télécharger la plaquette PDF
        </a>
        <Link
          href="/admissions"
          className="inline-flex rounded-md bg-iua-sun px-5 py-3 text-sm font-semibold text-iua-navy"
        >
          {tc("apply")}
        </Link>
        <Link href="/formations" className="inline-flex rounded-md border border-iua-navy/15 px-5 py-3 text-sm font-semibold text-iua-navy">
          Toutes les formations
        </Link>
      </div>

      <dl className="mb-10 grid gap-3 rounded-xl bg-white p-5 text-sm shadow-soft sm:grid-cols-2 lg:grid-cols-3">
        <Fact label="Code" value={detail.code} />
        <Fact label="Durée" value={`${detail.duration_years} an(s)`} />
        <Fact label="Niveau d'entrée" value={detail.entry_level || "—"} />
        <Fact label="Régime" value={detail.study_modes || "—"} />
        <Fact label="Lieu" value={detail.campus_location || "—"} />
        <Fact label="Secteur" value={detail.sector || "—"} />
        <Fact label="Stage" value={detail.internship_required ? "Obligatoire" : "Selon maquette"} />
        <Fact label="Responsable" value={detail.director_name || "—"} />
        <Fact label="Mots-clés" value={detail.keywords || "—"} />
      </dl>

      {body && (
        <section className="mb-10">
          <h2 className="font-display text-2xl text-iua-navy">Présentation</h2>
          <p className="mt-3 whitespace-pre-line text-sm leading-relaxed text-iua-muted">{body}</p>
        </section>
      )}

      {detail.admission_conditions && (
        <section className="mb-10">
          <h2 className="font-display text-2xl text-iua-navy">Admission</h2>
          <p className="mt-3 whitespace-pre-line text-sm leading-relaxed text-iua-muted">
            {detail.admission_conditions}
          </p>
        </section>
      )}

      {detail.course_units?.length > 0 && (
        <section className="mb-10">
          <h2 className="font-display text-2xl text-iua-navy">Parcours et maquette</h2>
          <div className="mt-4 space-y-4">
            {detail.course_units.map((u) => (
              <article key={u.code} className="rounded-xl bg-white p-5 shadow-soft">
                <p className="text-xs uppercase tracking-wide text-iua-cyan">Semestre {u.semester}</p>
                <h3 className="mt-1 font-semibold text-iua-navy">
                  {u.code} — {u.name}
                </h3>
                <p className="text-xs text-iua-muted">{u.credits} ECTS</p>
                {u.subjects?.length > 0 && (
                  <ul className="mt-3 space-y-1 text-sm text-iua-muted">
                    {u.subjects.map((s) => (
                      <li key={s.code}>
                        {s.code} {s.name}
                        {s.hours ? ` · ${s.hours} h` : ""}
                        {s.coefficient ? ` · coef ${s.coefficient}` : ""}
                      </li>
                    ))}
                  </ul>
                )}
              </article>
            ))}
          </div>
        </section>
      )}

      {detail.careers && (
        <section className="mb-10">
          <h2 className="font-display text-2xl text-iua-navy">Débouchés</h2>
          <p className="mt-3 whitespace-pre-line text-sm leading-relaxed text-iua-muted">{detail.careers}</p>
        </section>
      )}

      {detail.contact_info && (
        <section>
          <h2 className="font-display text-2xl text-iua-navy">Contact</h2>
          <p className="mt-3 whitespace-pre-line text-sm leading-relaxed text-iua-muted">{detail.contact_info}</p>
        </section>
      )}
    </PublicPage>
  );
}

function Fact({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <dt className="text-xs uppercase tracking-wide text-iua-muted">{label}</dt>
      <dd className="mt-1 font-medium text-iua-navy">{value}</dd>
    </div>
  );
}
