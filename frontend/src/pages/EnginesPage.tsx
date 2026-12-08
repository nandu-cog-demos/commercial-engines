import { useState } from "react";
import { Link } from "react-router-dom";
import { api, EngineSort } from "../api";
import { useApi } from "../useApi";

export function EnginesPage() {
  const [sort, setSort] = useState<EngineSort | null>(null);
  const { data, error, loading } = useApi(() => api.engines(sort ?? undefined), [sort?.order]);
  const [filter, setFilter] = useState("");

  const toggleCsnSort = () =>
    setSort({ field: "csn", order: sort?.order === "desc" ? "asc" : "desc" });
  const ariaSort = sort ? (sort.order === "desc" ? "descending" : "ascending") : "none";
  const sortLabel = sort
    ? `Sort by CSN, currently ${ariaSort}`
    : "Sort by CSN, currently not sorted";

  if (loading && !data) return <p className="muted">Loading engines…</p>;
  if (error) return <p className="error">{error}</p>;

  const engines = (data ?? []).filter((e) =>
    `${e.serial} ${e.operatorName} ${e.family}`.toLowerCase().includes(filter.toLowerCase()),
  );

  return (
    <section>
      <div className="page-head">
        <h1>Engines</h1>
        <input
          placeholder="Filter by serial, operator or family"
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
        />
      </div>
      <table>
        <thead>
          <tr>
            <th>Serial</th>
            <th>Family</th>
            <th>Operator</th>
            <th className="num" aria-sort={ariaSort}>
              <button
                type="button"
                className="sort-button"
                onClick={toggleCsnSort}
                aria-label={sortLabel}
              >
                CSN
                <span className="sort-arrow" aria-hidden="true">
                  {sort ? (sort.order === "desc" ? "▼" : "▲") : "↕"}
                </span>
              </button>
            </th>
            <th className="num">TSN</th>
            <th>Position</th>
          </tr>
        </thead>
        <tbody>
          {engines.map((e) => (
            <tr key={e.id}>
              <td>
                <Link to={`/engines/${e.id}`}>{e.serial}</Link>
              </td>
              <td>{e.family}</td>
              <td>
                {e.operatorName} <span className="muted">({e.operatorCode})</span>
              </td>
              <td className="num">{e.csn.toLocaleString()}</td>
              <td className="num">{e.tsn.toLocaleString()}</td>
              <td>{e.position ?? "—"}</td>
            </tr>
          ))}
          {engines.length === 0 && (
            <tr>
              <td colSpan={6} className="muted">
                No engines match this filter.
              </td>
            </tr>
          )}
        </tbody>
      </table>
    </section>
  );
}
