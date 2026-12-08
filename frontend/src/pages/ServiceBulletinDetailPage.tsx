import { Link, useParams, useSearchParams } from "react-router-dom";
import { ApiError, BulletinImpactEngine, ImpactFocus, api, triageCsvUrl } from "../api";
import { useApi } from "../useApi";

export function ServiceBulletinDetailPage() {
  const { id } = useParams();
  const sbId = Number(id);
  const [searchParams, setSearchParams] = useSearchParams();
  const focus: ImpactFocus | null = searchParams.get("focus") === "open" ? "open" : null;
  const impact = useApi(
    () =>
      Number.isInteger(sbId) && sbId > 0
        ? api.serviceBulletinImpact(sbId, focus)
        : Promise.reject(new ApiError(404, null)),
    [sbId, focus],
  );
  const setFocus = (next: ImpactFocus | null) =>
    setSearchParams(next ? { focus: next } : {});

  const back = (
    <Link className="back-link" to="/service-bulletins">
      ← Service Bulletins
    </Link>
  );

  if (impact.loading && impact.data?.bulletin.id !== sbId) return <p className="muted">Loading bulletin impact…</p>;
  if (impact.errorStatus === 404)
    return (
      <section>
        {back}
        <p className="error">Service bulletin not found</p>
      </section>
    );
  if (impact.error || !impact.data)
    return (
      <section>
        {back}
        <p className="error">{impact.error ?? "Could not load bulletin"}</p>
      </section>
    );

  const { bulletin: sb, engines, focus: shownFocus } = impact.data;

  return (
    <section>
      {back}
      <div className="page-head">
        <h1>{sb.sbNumber}</h1>
        <div className="head-chips">
          <span className={`chip cat-${sb.category.toLowerCase()}`}>{sb.category}</span>
          <span className={`chip status-${sb.status.toLowerCase()}`}>{sb.status}</span>
        </div>
      </div>
      <p className="muted">{sb.title}</p>

      <dl className="facts">
        <div>
          <dt>Family</dt>
          <dd>{sb.family}</dd>
        </div>
        <div>
          <dt>Applicability ranges</dt>
          <dd>{sb.applicabilityRanges}</dd>
        </div>
        <div>
          <dt>Related AD</dt>
          <dd>{sb.relatedAdNumber ?? "—"}</dd>
        </div>
        <div>
          <dt>Deadline (cycles)</dt>
          <dd>{sb.complianceDeadlineCycles?.toLocaleString() ?? "—"}</dd>
        </div>
      </dl>

      <div className="triage-head">
        <h2 className="section-title">
          {shownFocus ? "Open work" : "Applicable engines"} ({engines.length})
        </h2>
        <label className="toggle">
          <input
            type="checkbox"
            checked={focus === "open"}
            onChange={(e) => setFocus(e.target.checked ? "open" : null)}
          />
          Open work only
        </label>
        {focus && (
          <button type="button" className="link-button" onClick={() => setFocus(null)}>
            Clear
          </button>
        )}
        <a className="download-link" href={triageCsvUrl(sb.id, shownFocus)} download>
          Download CSV
        </a>
      </div>
      <table>
        <thead>
          <tr>
            <th>Serial</th>
            <th>Operator</th>
            <th className="num">CSN</th>
            <th>Recorded status</th>
            <th>Complied</th>
            <th className="num">At CSN</th>
            <th className="num">Cycle margin</th>
            <th>Overdue</th>
            <th>Position</th>
          </tr>
        </thead>
        <tbody>
          {engines.length === 0 ? (
            <tr className="empty-row">
              <td colSpan={9}>
                {shownFocus
                  ? "No open work for this bulletin."
                  : "No engines in the fleet match this bulletin's family and serial ranges."}
              </td>
            </tr>
          ) : (
            engines.map((e) => (
              <tr key={e.engineId} className={e.overdue ? "overdue-row" : undefined}>
                <td>
                  <Link to={`/engines/${e.engineId}`}>{e.serial}</Link>
                </td>
                <td>
                  {e.operatorName} <span className="muted">({e.operatorCode})</span>
                </td>
                <td className="num">{e.csn.toLocaleString()}</td>
                <td>
                  <span className={`chip rec-${e.recordedStatus.toLowerCase()}`}>
                    {recordedStatusLabel(e)}
                  </span>
                </td>
                <td>{e.compliedDate ?? "—"}</td>
                <td className="num">{e.compliedAtCsn?.toLocaleString() ?? "—"}</td>
                <td className="num">{e.cycleMarginLabel}</td>
                <td>{e.overdue ? <span className="badge-overdue">Overdue</span> : "—"}</td>
                <td>{e.position ?? "—"}</td>
              </tr>
            ))
          )}
        </tbody>
      </table>
    </section>
  );
}

function recordedStatusLabel(e: BulletinImpactEngine): string {
  return e.recordedStatus === "NO_RECORD" ? "No record" : e.recordedStatus;
}
