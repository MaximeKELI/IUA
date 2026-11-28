"use client";

import { useTranslations } from "next-intl";
import { useEffect, useState } from "react";
import { PortalShell } from "@/components/PortalShell";
import { apiGet, apiSend, unwrapList } from "@/lib/api";
import type { Page } from "@/lib/api";
import { studentNav } from "@/lib/navigation";
import { useAuthToken } from "@/lib/useAuthToken";

type Opp = {
  id: string;
  title: string;
  company: string;
  kind: string;
  location: string;
  description: string;
  url: string;
  deadline: string | null;
};
type App = { id: string; opportunity: string; opportunity_title: string; status: string };

export default function CareerPage() {
  const tPortal = useTranslations("portal");
  const { token, ready } = useAuthToken();
  const [items, setItems] = useState<Opp[]>([]);
  const [apps, setApps] = useState<App[]>([]);
  const [msg, setMsg] = useState<string | null>(null);

  async function load() {
    if (!token) return;
    const [ops, myApps] = await Promise.all([
      apiGet<Page<Opp>>("/student/careers/", token),
      apiGet<Page<App>>("/student/career-applications/", token),
    ]);
    setItems(unwrapList(ops));
    setApps(unwrapList(myApps));
  }

  useEffect(() => {
    if (!ready || !token) return;
    load().catch((e) => setMsg(e instanceof Error ? e.message : "Erreur"));
  }, [ready, token]);

  async function apply(id: string) {
    if (!token) return;
    setMsg(null);
    try {
      await apiSend("/student/career-applications/", token, "POST", {
        opportunity: id,
        cover_note: "Candidature via Digital Campus",
      });
      await load();
      setMsg("Candidature envoyée.");
    } catch (e) {
      setMsg(e instanceof Error ? e.message : "Échec candidature");
    }
  }

  const applied = new Set(apps.map((a) => a.opportunity));

  return (
    <PortalShell title={tPortal("student.space")} nav={studentNav}>
      <h1 className="font-display text-3xl text-iua-navy">{tPortal("pages.student.carriere")}</h1>
      <p className="mt-2 text-sm text-iua-muted">Offres et candidatures en un clic.</p>
      {msg && <p className="mt-4 text-sm text-iua-navy">{msg}</p>}
      {apps.length > 0 && (
        <p className="mt-4 text-sm text-iua-muted">
          {apps.length} candidature{apps.length > 1 ? "s" : ""} :{" "}
          {apps.map((a) => `${a.opportunity_title} (${a.status})`).join(" · ")}
        </p>
      )}
      <div className="mt-8 space-y-3">
        {items.map((o) => (
          <article key={o.id} className="rounded-xl bg-white p-5 shadow-soft">
            <p className="text-xs uppercase text-iua-cyan">{o.kind}</p>
            <h2 className="font-display text-xl text-iua-navy">{o.title}</h2>
            <p className="text-sm text-iua-muted">
              {o.company} · {o.location}
            </p>
            <p className="mt-2 text-sm text-iua-muted">{o.description}</p>
            <div className="mt-3 flex flex-wrap gap-3">
              {o.url && (
                <a href={o.url} target="_blank" rel="noreferrer" className="text-sm font-semibold text-iua-cyan">
                  Voir →
                </a>
              )}
              {applied.has(o.id) ? (
                <span className="text-sm text-iua-muted">Déjà candidaté</span>
              ) : (
                <button
                  type="button"
                  onClick={() => void apply(o.id)}
                  className="text-sm font-semibold text-iua-navy"
                >
                  Postuler
                </button>
              )}
            </div>
          </article>
        ))}
      </div>
    </PortalShell>
  );
}
