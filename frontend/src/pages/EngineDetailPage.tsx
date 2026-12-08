import { useState } from "react";
import { useParams } from "react-router-dom";
import { api } from "../api";
import { useApi } from "../useApi";

type Tab = "overview" | "sb-records" | "shop-visits";

const NOT_RECORDED = "Not recorded";

export function EngineDetailPage() {
  const { id } = useParams();
  const engineId = Number(id);
  const [tab, setTab] = useState<Tab>("overview");
  const engine = useApi(() => api.engine(engineId), [engineId]);
  const records = useApi(() => api.engineSbRecords(engineId), [engineId]);
  const visits = useApi(() => api.engineShopVisits(engineId), [engineId]);

  if (engine.loading) return <p className="muted">Loading engine…</p>;
  if (engine.error || !engine.data) return <p className="error">{engine.error ?? "Not found"}</p>;

  const e = engine.data;

  return (
    <section>
      <div className="page-head">
        <h1>{e.serial}</h1>
        <span className="chip">{e.family}</span>
      </div>
      <p className="muted">
        {e.operatorName} ({e.operatorCode}) · {e.position ?? "unassigned"}
      </p>

      <div className="tabs">
        <button className={tab === "overview" ? "active" : ""} onClick={() => setTab("overview")}>
          Overview
        </button>
        <button
          className={tab === "sb-records" ? "active" : ""}
          onClick={() => setTab("sb-records")}
        >
          SB Records
        </button>
        <button
          className={tab === "shop-visits" ? "active" : ""}
          onClick={() => setTab("shop-visits")}
        >
          Shop Visits
        </button>
      </div>

      {tab === "overview" && (
        <dl className="facts">
          <div>
            <dt>Cycles since new</dt>
            <dd>{e.csn.toLocaleString()}</dd>
          </div>
          <div>
            <dt>Hours since new</dt>
            <dd>{e.tsn.toLocaleString()}</dd>
          </div>
          <div>
            <dt>Operator</dt>
            <dd>{e.operatorName}</dd>
          </div>
          <div>
            <dt>Position</dt>
            <dd>{e.position ?? "—"}</dd>
          </div>
        </dl>
      )}

      {tab === "sb-records" && (
        <div>
          <h2 className="section-title">Raw SB records</h2>
          <p className="muted note">
            Logged records as entered. They do not imply applicability or compliance.
          </p>
          {records.loading ? (
            <p className="muted">Loading SB records…</p>
          ) : records.error ? (
            <p className="error">{records.error}</p>
          ) : (records.data ?? []).length === 0 ? (
            <p className="muted">No SB records logged for this engine.</p>
          ) : (
            <table>
              <thead>
                <tr>
                  <th>SB</th>
                  <th>Title</th>
                  <th>Status</th>
                  <th>Complied</th>
                  <th className="num">At CSN</th>
                </tr>
              </thead>
              <tbody>
                {(records.data ?? []).map((r) => (
                  <tr key={r.id}>
                    <td>{r.sbNumber}</td>
                    <td>{r.sbTitle}</td>
                    <td>{r.status}</td>
                    <td className={r.compliedDate ? "" : "muted"}>
                      {r.compliedDate ?? NOT_RECORDED}
                    </td>
                    <td className={r.compliedAtCsn === null ? "num muted" : "num"}>
                      {r.compliedAtCsn?.toLocaleString() ?? NOT_RECORDED}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}

      {tab === "shop-visits" && (
        <table>
          <thead>
            <tr>
              <th>Shop</th>
              <th>Workscope</th>
              <th>Inducted</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {(visits.data ?? []).map((v) => (
              <tr key={v.id}>
                <td>{v.shop}</td>
                <td>{v.workscope}</td>
                <td>{v.inductedOn}</td>
                <td>{v.status}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}
