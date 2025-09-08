"use client";
import { useState, useEffect } from "react";
import { API, createProject, addArtifact, generateTests, listSuites, listCases } from "../lib/api";

type Suite = { id: number; name: string; description?: string };
type Case = { id: number; title: string; expected_result: string; priority: string; steps: string[]; tags: string[] };

export default function Home() {
  const [projectId, setProjectId] = useState<number | null>(null);
  const [name, setName] = useState("");
  const [domain, setDomain] = useState("");
  const [description, setDescription] = useState("");
  const [artifactType, setArtifactType] = useState("requirements");
  const [artifactContent, setArtifactContent] = useState("");
  const [suites, setSuites] = useState<Suite[]>([]);
  const [casesBySuite, setCasesBySuite] = useState<Record<number, Case[]>>({});

  const refreshSuites = async () => {
    if (!projectId) return;
    const s = await listSuites(projectId);
    setSuites(s);
  };

  const loadCases = async (suiteId: number) => {
    const cs = await listCases(suiteId);
    setCasesBySuite(prev => ({ ...prev, [suiteId]: cs }));
  };

  const onCreateProject = async () => {
    const p = await createProject({ name, description, domain });
    setProjectId(p.id);
    setSuites([]);
    setCasesBySuite({});
    alert(`Project created: ${p.id}`);
  };

  const onAddArtifact = async () => {
    if (!projectId) return alert("Create a project first.");
    await addArtifact(projectId, { type: artifactType, content: artifactContent });
    setArtifactContent("");
    alert("Artifact added.");
  };

  const onGenerate = async () => {
    if (!projectId) return alert("Create a project first.");
    await generateTests(projectId);
    await refreshSuites();
    alert("Tests generated.");
  };

  useEffect(() => { if (projectId) refreshSuites(); }, [projectId]);

  return (
    <main style={{ padding: 24, fontFamily: "ui-sans-serif" }}>
      <h1>TestGen</h1>

      <section style={{ display: "grid", gap: 12, maxWidth: 800, marginTop: 12 }}>
        <h2>1) Create Project</h2>
        <input placeholder="Project name" value={name} onChange={e=>setName(e.target.value)} />
        <input placeholder="Domain (e.g. fintech)" value={domain} onChange={e=>setDomain(e.target.value)} />
        <textarea placeholder="Description" value={description} onChange={e=>setDescription(e.target.value)} />
        <button onClick={onCreateProject}>Create Project</button>
        {projectId && <div>Current Project ID: <b>{projectId}</b></div>}
      </section>

      <section style={{ display: "grid", gap: 12, maxWidth: 800, marginTop: 24 }}>
        <h2>2) Add Artifacts</h2>
        <select value={artifactType} onChange={e=>setArtifactType(e.target.value)}>
          <option value="requirements">requirements</option>
          <option value="user_story">user_story</option>
          <option value="code_ref">code_ref</option>
        </select>
        <textarea rows={6} placeholder="Paste requirements/user stories…" value={artifactContent} onChange={e=>setArtifactContent(e.target.value)} />
        <button onClick={onAddArtifact}>Add Artifact</button>
      </section>

      <section style={{ marginTop: 24 }}>
        <h2>3) Generate Tests</h2>
        <button onClick={onGenerate}>Generate with LLM</button>
      </section>

      <section style={{ marginTop: 24 }}>
        <h2>4) Suites & Cases</h2>
        <div style={{ display: "grid", gap: 12 }}>
          {suites.map(s => (
            <div key={s.id} style={{ border: "1px solid #444", padding: 12, borderRadius: 8 }}>
              <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
                <b>{s.name}</b>
                <button onClick={() => loadCases(s.id)}>Load Cases</button>
                {projectId && (
                  <>
                    <a href={`${API}/api/projects/${projectId}/export/csv`} target="_blank" rel="noreferrer">CSV</a>
                    <a href={`${API}/api/projects/${projectId}/export/pytest`} target="_blank" rel="noreferrer">PyTest</a>
                  </>
                )}
              </div>
              <div>{s.description}</div>
              {(casesBySuite[s.id] || []).map(tc => (
                <details key={tc.id} style={{ marginTop: 8 }}>
                  <summary>{tc.title} — {tc.priority}</summary>
                  <ul>{tc.steps.map((st, i)=><li key={i}>{st}</li>)}</ul>
                  <div><i>Expected:</i> {tc.expected_result}</div>
                </details>
              ))}
            </div>
          ))}
        </div>
      </section>
    </main>
  );
}
