"use client";

import { FormEvent, useState } from "react";
import { useTranslations } from "next-intl";

const API_URL = (process.env.NEXT_PUBLIC_API_URL || "/api/v1").replace(/\/$/, "");

export function EquivalenceRequestForm() {
  const tc = useTranslations("common");
  const [token, setToken] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function onSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    const fd = new FormData(e.currentTarget);
    try {
      const res = await fetch(`${API_URL}/equivalences/`, {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify({
          full_name: String(fd.get("full_name") || ""),
          email: String(fd.get("email") || ""),
          country: String(fd.get("country") || ""),
          source_diploma: String(fd.get("source_diploma") || ""),
          target_program: String(fd.get("target_program") || ""),
          notes: String(fd.get("notes") || ""),
          documents: [],
        }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data?.detail || data?.message || `Erreur ${res.status}`);
      setToken(data.tracking_token || null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Échec");
    } finally {
      setBusy(false);
    }
  }

  if (token) {
    return (
      <div className="rounded-xl bg-white p-5 text-sm shadow-soft">
        <p className="font-semibold text-iua-navy">Demande d&apos;équivalence enregistrée.</p>
        <p className="mt-2">
          Token de suivi : <code className="rounded bg-iua-mist px-2 py-1 font-mono text-xs">{token}</code>
        </p>
      </div>
    );
  }

  return (
    <form onSubmit={onSubmit} className="mt-8 grid gap-3 rounded-xl bg-white p-5 shadow-soft md:grid-cols-2">
      {error && <p className="md:col-span-2 text-sm text-red-700">{error}</p>}
      <input required name="full_name" placeholder="Nom complet" className="rounded-md border border-iua-navy/15 px-3 py-2 text-sm" />
      <input required name="email" type="email" placeholder="E-mail" className="rounded-md border border-iua-navy/15 px-3 py-2 text-sm" />
      <input name="country" placeholder="Pays" className="rounded-md border border-iua-navy/15 px-3 py-2 text-sm" />
      <input required name="source_diploma" placeholder="Diplôme d'origine" className="rounded-md border border-iua-navy/15 px-3 py-2 text-sm" />
      <input name="target_program" placeholder="Formation IUA visée" className="md:col-span-2 rounded-md border border-iua-navy/15 px-3 py-2 text-sm" />
      <textarea name="notes" placeholder="Précisions" rows={3} className="md:col-span-2 rounded-md border border-iua-navy/15 px-3 py-2 text-sm" />
      <button type="submit" disabled={busy} className="rounded-md bg-iua-navy px-4 py-2.5 text-sm font-semibold text-white md:col-span-2 disabled:opacity-60">
        {busy ? tc("loading") : "Déposer une demande d'équivalence"}
      </button>
    </form>
  );
}
