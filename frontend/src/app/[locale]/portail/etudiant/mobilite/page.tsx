"use client";

import { FormEvent, useEffect, useState } from "react";
import { useTranslations } from "next-intl";
import { PortalShell } from "@/components/PortalShell";
import { apiGet, apiSend, unwrapList } from "@/lib/api";
import type { Page } from "@/lib/api";
import { studentNav } from "@/lib/navigation";
import { useAuthToken } from "@/lib/useAuthToken";

type Row = {
  id: string;
  partner_name: string;
  destination_country: string;
  program_interest: string;
  semester: string;
  status: string;
  staff_note: string;
};

export default function MobilityPage() {
  const tPortal = useTranslations("portal");
  const { token, ready } = useAuthToken();
  const [rows, setRows] = useState<Row[]>([]);
  const [msg, setMsg] = useState<string | null>(null);

  function load() {
    if (!token) return Promise.resolve();
    return apiGet<Page<Row>>("/student/mobility/", token).then((d) => setRows(unwrapList(d)));
  }

  useEffect(() => {
    if (!ready || !token) return;
    load().catch((e) => setMsg(e instanceof Error ? e.message : "Erreur"));
  }, [ready, token]);

  async function onSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!token) return;
    const fd = new FormData(e.currentTarget);
    setMsg(null);
    try {
      await apiSend("/student/mobility/", token, "POST", {
        partner_name: String(fd.get("partner_name") || ""),
        destination_country: String(fd.get("destination_country") || ""),
        program_interest: String(fd.get("program_interest") || ""),
        semester: String(fd.get("semester") || ""),
        motivation: String(fd.get("motivation") || ""),
      });
      e.currentTarget.reset();
      await load();
      setMsg("Demande de mobilité envoyée.");
    } catch (err) {
      setMsg(err instanceof Error ? err.message : "Échec");
    }
  }

  return (
    <PortalShell title={tPortal("student.space")} nav={studentNav}>
      <h1 className="font-display text-3xl text-iua-navy">Mobilité</h1>
      <p className="mt-2 text-sm text-iua-muted">
        Demande d&apos;échange / séjour à l&apos;étranger — suivi RI.
      </p>
      {msg && <p className="mt-4 text-sm text-iua-navy">{msg}</p>}

      <form onSubmit={onSubmit} className="mt-8 grid gap-3 rounded-xl bg-white p-5 shadow-soft md:grid-cols-2">
        <input name="destination_country" required placeholder="Pays de destination" className="rounded-md border border-iua-navy/15 px-3 py-2 text-sm" />
        <input name="partner_name" placeholder="Université partenaire" className="rounded-md border border-iua-navy/15 px-3 py-2 text-sm" />
        <input name="program_interest" placeholder="Programme / discipline" className="rounded-md border border-iua-navy/15 px-3 py-2 text-sm" />
        <input name="semester" placeholder="Semestre (ex. S1 2027)" className="rounded-md border border-iua-navy/15 px-3 py-2 text-sm" />
        <textarea name="motivation" placeholder="Motivation" className="md:col-span-2 rounded-md border border-iua-navy/15 px-3 py-2 text-sm" rows={3} />
        <button type="submit" className="rounded-md bg-iua-navy px-4 py-2.5 text-sm font-semibold text-white md:col-span-2">
          Envoyer la demande
        </button>
      </form>

      <ul className="mt-8 space-y-3">
        {rows.map((r) => (
          <li key={r.id} className="rounded-xl bg-white p-4 shadow-soft text-sm">
            <p className="font-semibold text-iua-navy">
              {r.destination_country} · {r.status}
            </p>
            <p className="text-iua-muted">
              {r.partner_name || "—"} · {r.program_interest || "—"} · {r.semester || "—"}
            </p>
            {r.staff_note && <p className="mt-1 text-iua-muted">Note RI : {r.staff_note}</p>}
          </li>
        ))}
      </ul>
    </PortalShell>
  );
}
