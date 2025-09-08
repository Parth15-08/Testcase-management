export const API = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

export async function createProject(body: {name: string; description?: string; domain?: string}) {
  const r = await fetch(`${API}/api/projects`, { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify(body) });
  if(!r.ok) throw new Error(await r.text());
  return r.json();
}

export async function addArtifact(projectId: number, body: {type: string; content: string}) {
  const r = await fetch(`${API}/api/projects/${projectId}/artifacts`, { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify(body) });
  if(!r.ok) throw new Error(await r.text());
  return r.json();
}

export async function generateTests(projectId: number) {
  const r = await fetch(`${API}/api/projects/${projectId}/generate`, { method: "POST" });
  if(!r.ok) throw new Error(await r.text());
  return r.json();
}

export async function listSuites(projectId: number) {
  const r = await fetch(`${API}/api/projects/${projectId}/testsuites`, { cache: "no-store" });
  if(!r.ok) throw new Error(await r.text());
  return r.json();
}

export async function listCases(suiteId: number) {
  const r = await fetch(`${API}/api/testsuites/${suiteId}/testcases`, { cache: "no-store" });
  if(!r.ok) throw new Error(await r.text());
  return r.json();
}
