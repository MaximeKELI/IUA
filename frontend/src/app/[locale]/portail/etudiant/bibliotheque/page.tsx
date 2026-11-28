"use client";

import { useTranslations } from "next-intl";
import { useEffect, useState } from "react";
import { PortalShell } from "@/components/PortalShell";
import { apiGet, apiSend, unwrapList } from "@/lib/api";
import type { Page } from "@/lib/api";
import { studentNav } from "@/lib/navigation";
import { useAuthToken } from "@/lib/useAuthToken";

type Item = {
  id: string;
  title: string;
  author: string;
  kind: string;
  subject_tags: string;
  available: boolean;
  url: string;
};
type Loan = {
  id: string;
  item: string;
  item_title: string;
  due_at: string;
  status: string;
};

export default function LibraryPage() {
  const tPortal = useTranslations("portal");
  const { token, ready } = useAuthToken();
  const [items, setItems] = useState<Item[]>([]);
  const [loans, setLoans] = useState<Loan[]>([]);
  const [q, setQ] = useState("");
  const [msg, setMsg] = useState<string | null>(null);

  async function load() {
    if (!token) return;
    const [lib, myLoans] = await Promise.all([
      apiGet<Page<Item>>("/student/library/?page_size=100", token),
      apiGet<Page<Loan>>("/student/library-loans/?page_size=50", token),
    ]);
    setItems(unwrapList(lib));
    setLoans(unwrapList(myLoans));
  }

  useEffect(() => {
    if (!ready || !token) return;
    load().catch((e) => setMsg(e instanceof Error ? e.message : "Erreur"));
  }, [ready, token]);

  async function borrow(id: string) {
    if (!token) return;
    setMsg(null);
    try {
      await apiSend("/student/library-loans/borrow/", token, "POST", { item: id });
      await load();
      setMsg("Emprunt enregistré (21 jours).");
    } catch (e) {
      setMsg(e instanceof Error ? e.message : "Emprunt impossible");
    }
  }

  async function returnLoan(id: string) {
    if (!token) return;
    await apiSend(`/student/library-loans/${id}/return_loan/`, token, "POST", {});
    await load();
  }

  const filtered = items.filter(
    (i) => !q || `${i.title} ${i.author} ${i.subject_tags}`.toLowerCase().includes(q.toLowerCase()),
  );

  return (
    <PortalShell title={tPortal("student.space")} nav={studentNav}>
      <h1 className="font-display text-3xl text-iua-navy">{tPortal("pages.student.bibliotheque")}</h1>
      <p className="mt-2 text-sm text-iua-muted">Catalogue et emprunts (max. 3 actifs).</p>
      {msg && <p className="mt-4 text-sm text-iua-navy">{msg}</p>}

      {loans.filter((l) => l.status === "active").length > 0 && (
        <section className="mt-6 rounded-xl bg-white p-4 shadow-soft">
          <h2 className="font-semibold text-iua-navy">Mes emprunts</h2>
          <ul className="mt-2 space-y-2 text-sm">
            {loans
              .filter((l) => l.status === "active")
              .map((l) => (
                <li key={l.id} className="flex items-center justify-between gap-3">
                  <span>
                    {l.item_title} · à rendre le {new Date(l.due_at).toLocaleDateString()}
                  </span>
                  <button
                    type="button"
                    onClick={() => void returnLoan(l.id)}
                    className="text-xs font-semibold text-iua-cyan"
                  >
                    Rendre
                  </button>
                </li>
              ))}
          </ul>
        </section>
      )}

      <input
        value={q}
        onChange={(e) => setQ(e.target.value)}
        placeholder="Rechercher…"
        className="mt-6 w-full max-w-md rounded-md border border-iua-navy/15 px-3 py-2 text-sm"
      />
      <div className="mt-6 grid gap-4 md:grid-cols-2">
        {filtered.map((i) => (
          <article key={i.id} className="rounded-xl bg-white p-5 shadow-soft">
            <p className="text-xs uppercase text-iua-cyan">
              {i.kind} · {i.available ? "Disponible" : "Emprunté"}
            </p>
            <h2 className="mt-1 font-display text-xl text-iua-navy">{i.title}</h2>
            <p className="text-sm text-iua-muted">{i.author}</p>
            <p className="mt-2 text-xs text-iua-muted">{i.subject_tags}</p>
            <div className="mt-3 flex flex-wrap gap-3">
              {i.url && (
                <a href={i.url} className="text-sm font-semibold text-iua-cyan" target="_blank" rel="noreferrer">
                  Lire →
                </a>
              )}
              {i.available && (
                <button
                  type="button"
                  onClick={() => void borrow(i.id)}
                  className="text-sm font-semibold text-iua-navy"
                >
                  Emprunter
                </button>
              )}
            </div>
          </article>
        ))}
      </div>
    </PortalShell>
  );
}
