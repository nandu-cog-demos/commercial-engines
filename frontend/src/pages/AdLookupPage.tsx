import { FormEvent, useState } from "react";
import { api, ServiceBulletin } from "../api";
import { useApi } from "../useApi";

export function AdLookupPage() {
  const [input, setInput] = useState("");
  const [term, setTerm] = useState<string | null>(null);
  const [blankSubmit, setBlankSubmit] = useState(false);
  const [submissions, setSubmissions] = useState(0);
  const results = useApi<ServiceBulletin[] | null>(
    () => (term === null ? Promise.resolve(null) : api.adLookup(term)),
    [term, submissions],
  );

  function onSubmit(e: FormEvent) {
    e.preventDefault();
    const trimmed = input.trim();
    setBlankSubmit(trimmed === "");
    setTerm(trimmed === "" ? null : trimmed);
    if (trimmed !== "") setSubmissions((n) => n + 1);
  }

  return (
    <section>
      <div className="page-head">
        <h1>AD Lookup</h1>
        <form className="search-form" role="search" onSubmit={onSubmit}>
          <input
            aria-label="AD number"
            placeholder="AD number, e.g. 2025-14-07"
            value={input}
            onChange={(e) => setInput(e.target.value)}
          />
          <button type="submit">Look up</button>
        </form>
      </div>

      {term === null && (
        <p className={blankSubmit ? "error" : "muted"} role="status">
          {blankSubmit
            ? "Enter an AD number to look up."
            : "Enter a full or partial AD number to find the service bulletins that reference it."}
        </p>
      )}
      {term !== null && results.loading && <p className="muted">Looking up bulletins…</p>}
      {term !== null && results.error && <p className="error">{results.error}</p>}
      {term !== null && !results.loading && !results.error && results.data && (
        <table>
          <thead>
            <tr>
              <th>Number</th>
              <th>Title</th>
              <th>Family</th>
              <th>Category</th>
              <th>Status</th>
              <th>Related AD</th>
            </tr>
          </thead>
          <tbody>
            {results.data.length === 0 ? (
              <tr>
                <td colSpan={6} className="muted">
                  No bulletins reference an AD matching &lsquo;{term}&rsquo;.
                </td>
              </tr>
            ) : (
              results.data.map((s) => (
                <tr key={s.id}>
                  <td>{s.sbNumber}</td>
                  <td>{s.title}</td>
                  <td>{s.family}</td>
                  <td>
                    <span className={`chip cat-${s.category.toLowerCase()}`}>{s.category}</span>
                  </td>
                  <td>{s.status}</td>
                  <td>{s.relatedAdNumber}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      )}
    </section>
  );
}
