"use client";
import { useEffect, useState } from "react";
import Workspace from "./workspace";

const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
type Project = { id: number; title: string; question: string };

export default function Home() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [title, setTitle] = useState("");
  const [question, setQuestion] = useState("");
  const [error, setError] = useState("");

  async function load() {
    try {
      const res = await fetch(`${API}/api/projects`);
      if (!res.ok) throw new Error();
      setProjects(await res.json());
      setError("");
    } catch {
      setError(`Could not load projects. Check that the backend is running at ${API}.`);
    }
  }
  useEffect(() => { load(); }, []);

  async function create(e: React.FormEvent) {
    e.preventDefault();
    try {
      const res = await fetch(`${API}/api/projects`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title, question }),
      });
      if (!res.ok) return setError("Enter a title and a question of at least 10 characters.");
      setTitle("");
      setQuestion("");
      await load();
    } catch {
      setError("Could not save the project. Check that the backend is running.");
    }
  }

  const field = "rounded border border-slate-300 bg-white p-2";
  return (
    <main className="mx-auto max-w-2xl p-6">
      <h1 className="text-2xl font-semibold">Research projects</h1>
      <form onSubmit={create} className="my-6 grid gap-3">
        <input className={field} aria-label="Title" placeholder="Project title" value={title} onChange={(e) => setTitle(e.target.value)} />
        <textarea className={field} aria-label="Research question" placeholder="Research question" rows={3} value={question} onChange={(e) => setQuestion(e.target.value)} />
        <button className="justify-self-start rounded bg-teal-800 px-4 py-2 text-white">Create project</button>
      </form>
      {error && <p role="alert" className="text-red-700">{error}</p>}
      {!error && projects.length === 0 && <p>No projects yet. Create one above.</p>}
      <ul className="divide-y divide-slate-200">
        {projects.map((p) => (
          <li key={p.id} className="py-3">
            <h2 className="font-medium">{p.title}</h2>
            <p className="text-slate-600">{p.question}</p>
            <Workspace api={API} id={p.id} />
          </li>
        ))}
      </ul>
    </main>
  );
}
