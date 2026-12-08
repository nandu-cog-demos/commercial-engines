import { Link, useParams } from "react-router-dom";
import { ApiError, api } from "../api";
import { useApi } from "../useApi";

export function ServiceBulletinDetailPage() {
  const { id } = useParams();
  const sbId = Number(id);
  const impact = useApi(
    () =>
      Number.isInteger(sbId) && sbId > 0
        ? api.serviceBulletinImpact(sbId)
        : Promise.reject(new ApiError(404, null)),
    [sbId],
  );

  const back = (
    <Link className="back-link" to="/service-bulletins">
      ← Service Bulletins
    </Link>
  );

  if (impact.loading) return <p className="muted">Loading bulletin impact…</p>;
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

  const { bulletin: sb, engines } = impact.data;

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

      <h2 className="section-title">Applicable engines ({engines.length})</h2>
      <table>
        <thead>
          <tr>
            <th>Serial</th>
            <th>Family</th>
            <th>Operator</th>
            <th className="num">CSN</th>
            <th>Position</th>
          </tr>
        </thead>
        <tbody>
          {engines.length === 0 ? (
            <tr className="empty-row">
              <td colSpan={5}>
                No engines in the fleet match this bulletin's family and serial ranges.
              </td>
            </tr>
          ) : (
            engines.map((e) => (
              <tr key={e.engineId}>
                <td>
                  <Link to={`/engines/${e.engineId}`}>{e.serial}</Link>
                </td>
                <td>{e.family}</td>
                <td>
                  {e.operatorName} <span className="muted">({e.operatorCode})</span>
                </td>
                <td className="num">{e.csn.toLocaleString()}</td>
                <td>{e.position ?? "—"}</td>
              </tr>
            ))
          )}
        </tbody>
      </table>
    </section>
  );
}
