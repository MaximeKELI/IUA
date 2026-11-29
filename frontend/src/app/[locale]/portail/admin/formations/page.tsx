"use client";

import { useTranslations } from "next-intl";
import { FormEvent, useEffect, useState } from "react";
import { PortalShell } from "@/components/PortalShell";
import { apiGet, apiSend, clearApiMemoryCache, Page, unwrapList } from "@/lib/api";
import { getAccessToken, getStoredUser } from "@/lib/auth";
import { resolveOpsNav, resolveOpsTitle } from "@/lib/portalCapabilities";
import { useAuthToken } from "@/lib/useAuthToken";

type Faculty = { id: string; name: string; code: string; institution: string; is_active: boolean };
type Program = {
  id: string;
  name: string;
  code: string;
  slug: string;
  faculty: string;
  degree_level: string;
  duration_years: number;
  is_active: boolean;
  is_public: boolean;
  entry_level: string;
  study_modes: string;
  internship_required: boolean;
  campus_location: string;
  sector: string;
  presentation: string;
  admission_conditions: string;
  careers: string;
  contact_info: string;
  keywords: string;
  director_name: string;
  description: string;
};
type Institution = { id: string; name: string; code: string };

const emptyProgram = {
  code: "",
  name: "",
  faculty: "",
  degree_level: "license",
  duration_years: 3,
  entry_level: "",
  study_modes: "Initial",
  internship_required: false,
  campus_location: "Abidjan · II Plateaux",
  sector: "",
  presentation: "",
  admission_conditions: "",
  careers: "",
  contact_info: "",
  keywords: "",
  director_name: "",
  description: "",
  is_public: true,
};

export default function AdminFormationsPage() {
  const tPortal = useTranslations("portal");
  const { token, ready } = useAuthToken();
  const roles = getStoredUser()?.roles || [];
  const [faculties, setFaculties] = useState<Faculty[]>([]);
  const [programs, setPrograms] = useState<Program[]>([]);
  const [institutions, setInstitutions] = useState<Institution[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [ok, setOk] = useState<string | null>(null);
  const [editing, setEditing] = useState<Program | null>(null);

  const [facultyForm, setFacultyForm] = useState({ code: "", name: "", institution: "" });
  const [programForm, setProgramForm] = useState({ ...emptyProgram });

  async function load() {
    if (!ready || !token) return;
    const [f, p, i] = await Promise.all([
      apiGet<Page<Faculty>>("/faculties/?page_size=100", token),
      apiGet<Page<Program>>("/programs/?page_size=100", token),
      apiGet<Page<Institution>>("/institutions/?page_size=50", token),
    ]);
    const inst = unwrapList(i);
    setInstitutions(inst);
    setFaculties(unwrapList(f));
    setPrograms(unwrapList(p));
    if (!facultyForm.institution && inst[0]) {
      setFacultyForm((x) => ({ ...x, institution: inst[0].id }));
    }
  }

  useEffect(() => {
    load().catch((err) => setError(err instanceof Error ? err.message : "Erreur"));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ready, token]);

  async function createFaculty(e: FormEvent) {
    e.preventDefault();
    if (!ready || !token) return;
    setError(null);
    try {
      await apiSend("/faculties/", token, "POST", { ...facultyForm, is_active: true });
      setOk("Faculté créée.");
      setFacultyForm((f) => ({ ...f, code: "", name: "" }));
      clearApiMemoryCache();
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Échec");
    }
  }

  async function saveProgram(e: FormEvent) {
    e.preventDefault();
    if (!ready || !token) return;
    setError(null);
    const payload = {
      ...programForm,
      duration_years: Number(programForm.duration_years) || 3,
      is_active: true,
    };
    try {
      if (editing) {
        await apiSend(`/programs/${editing.id}/`, token, "PATCH", payload);
        setOk("Fiche formation mise à jour.");
      } else {
        await apiSend("/programs/", token, "POST", payload);
        setOk("Formation créée et publiable sur le catalogue.");
      }
      setEditing(null);
      setProgramForm({ ...emptyProgram, faculty: programForm.faculty });
      clearApiMemoryCache();
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Échec");
    }
  }

  function startEdit(p: Program) {
    setEditing(p);
    setProgramForm({
      code: p.code,
      name: p.name,
      faculty: p.faculty,
      degree_level: p.degree_level,
      duration_years: p.duration_years || 3,
      entry_level: p.entry_level || "",
      study_modes: p.study_modes || "",
      internship_required: !!p.internship_required,
      campus_location: p.campus_location || "",
      sector: p.sector || "",
      presentation: p.presentation || "",
      admission_conditions: p.admission_conditions || "",
      careers: p.careers || "",
      contact_info: p.contact_info || "",
      keywords: p.keywords || "",
      director_name: p.director_name || "",
      description: p.description || "",
      is_public: !!p.is_public,
    });
    setOk(null);
  }

  async function downloadBrochure(p: Program) {
    const access = getAccessToken() || token;
    if (!access) return;
    const api = (process.env.NEXT_PUBLIC_API_URL || "/api/v1").replace(/\/$/, "");
    const res = await fetch(`${api}/programs/${p.id}/brochure/`, {
      headers: { Authorization: `Bearer ${access}` },
      credentials: "include",
    });
    if (!res.ok) {
      setError("PDF indisponible");
      return;
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `plaquette-${p.slug || p.code}.pdf`;
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <PortalShell title={resolveOpsTitle(roles)} nav={resolveOpsNav(roles)}>
      <p className="text-xs uppercase tracking-[0.18em] text-iua-cyan">Référentiels</p>
      <h1 className="mt-2 font-display text-3xl text-iua-navy">{tPortal("pages.admin.formations")}</h1>
      <p className="mt-2 text-sm text-iua-muted">
        Facultés et fiches formations publiques (catalogue + plaquette PDF).
      </p>
      {error && <p className="mt-4 text-sm text-red-700">{error}</p>}
      {ok && <p className="mt-4 text-sm text-emerald-700">{ok}</p>}

      <div className="mt-8 grid gap-6 xl:grid-cols-[280px_1fr]">
        <section className="rounded-xl bg-white p-5 shadow-soft">
          <h2 className="font-display text-xl text-iua-navy">Facultés</h2>
          <ul className="mt-4 max-h-48 divide-y divide-iua-navy/10 overflow-auto text-sm">
            {faculties.map((f) => (
              <li key={f.id} className="flex justify-between py-2">
                <span className="font-medium text-iua-navy">{f.name}</span>
                <span className="text-iua-muted">{f.code}</span>
              </li>
            ))}
          </ul>
          <form onSubmit={createFaculty} className="mt-4 space-y-3 border-t border-iua-navy/10 pt-4">
            <input required placeholder="Code" value={facultyForm.code} onChange={(e) => setFacultyForm({ ...facultyForm, code: e.target.value })} className="w-full rounded-md border border-iua-navy/15 px-3 py-2 text-sm" />
            <input required placeholder="Nom" value={facultyForm.name} onChange={(e) => setFacultyForm({ ...facultyForm, name: e.target.value })} className="w-full rounded-md border border-iua-navy/15 px-3 py-2 text-sm" />
            <select required value={facultyForm.institution} onChange={(e) => setFacultyForm({ ...facultyForm, institution: e.target.value })} className="w-full rounded-md border border-iua-navy/15 px-3 py-2 text-sm">
              {institutions.map((i) => (
                <option key={i.id} value={i.id}>{i.name}</option>
              ))}
            </select>
            <button type="submit" className="rounded-md bg-iua-navy px-4 py-2 text-sm text-white">Ajouter la faculté</button>
          </form>
        </section>

        <div className="space-y-6">
          <section className="rounded-xl bg-white p-5 shadow-soft">
            <h2 className="font-display text-xl text-iua-navy">Programmes</h2>
            <ul className="mt-4 divide-y divide-iua-navy/10 text-sm">
              {programs.map((p) => (
                <li key={p.id} className="flex flex-wrap items-center justify-between gap-2 py-3">
                  <div>
                    <p className="font-medium text-iua-navy">{p.name}</p>
                    <p className="text-xs text-iua-muted">
                      {p.code} · {p.degree_level} · {p.is_public ? "Public" : "Brouillon"}
                      {p.slug ? ` · /formations/${p.slug}` : ""}
                    </p>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <button type="button" onClick={() => startEdit(p)} className="rounded-md border border-iua-navy/15 px-3 py-1.5 text-xs font-semibold">Éditer</button>
                    <button type="button" onClick={() => void downloadBrochure(p)} className="rounded-md border border-iua-navy/15 px-3 py-1.5 text-xs font-semibold">PDF</button>
                  </div>
                </li>
              ))}
            </ul>
          </section>

          <section className="rounded-xl bg-white p-5 shadow-soft">
            <h2 className="font-display text-xl text-iua-navy">
              {editing ? "Modifier la fiche" : "Nouvelle formation"}
            </h2>
            <form onSubmit={saveProgram} className="mt-4 grid gap-3 md:grid-cols-2">
              <input required placeholder="Code" value={programForm.code} onChange={(e) => setProgramForm({ ...programForm, code: e.target.value })} className="rounded-md border border-iua-navy/15 px-3 py-2 text-sm" />
              <input required placeholder="Nom" value={programForm.name} onChange={(e) => setProgramForm({ ...programForm, name: e.target.value })} className="rounded-md border border-iua-navy/15 px-3 py-2 text-sm" />
              <select required value={programForm.faculty} onChange={(e) => setProgramForm({ ...programForm, faculty: e.target.value })} className="rounded-md border border-iua-navy/15 px-3 py-2 text-sm">
                <option value="">Faculté…</option>
                {faculties.map((f) => (
                  <option key={f.id} value={f.id}>{f.name}</option>
                ))}
              </select>
              <select value={programForm.degree_level} onChange={(e) => setProgramForm({ ...programForm, degree_level: e.target.value })} className="rounded-md border border-iua-navy/15 px-3 py-2 text-sm">
                <option value="license">Licence</option>
                <option value="master">Master</option>
                <option value="doctorate">Doctorat</option>
                <option value="certificate">Certificat</option>
              </select>
              <input type="number" min={1} max={8} placeholder="Durée (années)" value={programForm.duration_years} onChange={(e) => setProgramForm({ ...programForm, duration_years: Number(e.target.value) })} className="rounded-md border border-iua-navy/15 px-3 py-2 text-sm" />
              <input placeholder="Niveau d'entrée (ex. BAC+3)" value={programForm.entry_level} onChange={(e) => setProgramForm({ ...programForm, entry_level: e.target.value })} className="rounded-md border border-iua-navy/15 px-3 py-2 text-sm" />
              <input placeholder="Régime (Initial, Continu…)" value={programForm.study_modes} onChange={(e) => setProgramForm({ ...programForm, study_modes: e.target.value })} className="rounded-md border border-iua-navy/15 px-3 py-2 text-sm" />
              <input placeholder="Campus / lieu" value={programForm.campus_location} onChange={(e) => setProgramForm({ ...programForm, campus_location: e.target.value })} className="rounded-md border border-iua-navy/15 px-3 py-2 text-sm" />
              <input placeholder="Secteur" value={programForm.sector} onChange={(e) => setProgramForm({ ...programForm, sector: e.target.value })} className="rounded-md border border-iua-navy/15 px-3 py-2 text-sm" />
              <input placeholder="Responsable pédagogique" value={programForm.director_name} onChange={(e) => setProgramForm({ ...programForm, director_name: e.target.value })} className="rounded-md border border-iua-navy/15 px-3 py-2 text-sm" />
              <input placeholder="Mots-clés" value={programForm.keywords} onChange={(e) => setProgramForm({ ...programForm, keywords: e.target.value })} className="md:col-span-2 rounded-md border border-iua-navy/15 px-3 py-2 text-sm" />
              <textarea placeholder="Présentation (catalogue)" rows={4} value={programForm.presentation} onChange={(e) => setProgramForm({ ...programForm, presentation: e.target.value })} className="md:col-span-2 rounded-md border border-iua-navy/15 px-3 py-2 text-sm" />
              <textarea placeholder="Conditions d'admission" rows={3} value={programForm.admission_conditions} onChange={(e) => setProgramForm({ ...programForm, admission_conditions: e.target.value })} className="md:col-span-2 rounded-md border border-iua-navy/15 px-3 py-2 text-sm" />
              <textarea placeholder="Débouchés" rows={3} value={programForm.careers} onChange={(e) => setProgramForm({ ...programForm, careers: e.target.value })} className="md:col-span-2 rounded-md border border-iua-navy/15 px-3 py-2 text-sm" />
              <textarea placeholder="Contact / renseignements" rows={2} value={programForm.contact_info} onChange={(e) => setProgramForm({ ...programForm, contact_info: e.target.value })} className="md:col-span-2 rounded-md border border-iua-navy/15 px-3 py-2 text-sm" />
              <label className="flex items-center gap-2 text-sm text-iua-navy">
                <input type="checkbox" checked={programForm.internship_required} onChange={(e) => setProgramForm({ ...programForm, internship_required: e.target.checked })} />
                Stage obligatoire
              </label>
              <label className="flex items-center gap-2 text-sm text-iua-navy">
                <input type="checkbox" checked={programForm.is_public} onChange={(e) => setProgramForm({ ...programForm, is_public: e.target.checked })} />
                Visible sur le catalogue public
              </label>
              <div className="md:col-span-2 flex flex-wrap gap-2">
                <button type="submit" className="rounded-md bg-iua-navy px-4 py-2 text-sm font-semibold text-white">
                  {editing ? "Enregistrer" : "Créer la formation"}
                </button>
                {editing && (
                  <button
                    type="button"
                    onClick={() => {
                      setEditing(null);
                      setProgramForm({ ...emptyProgram });
                    }}
                    className="rounded-md border border-iua-navy/15 px-4 py-2 text-sm"
                  >
                    Annuler
                  </button>
                )}
              </div>
            </form>
          </section>
        </div>
      </div>
    </PortalShell>
  );
}
