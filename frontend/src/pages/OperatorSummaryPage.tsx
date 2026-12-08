import { Link } from "react-router-dom";
import { api } from "../api";
import { useApi } from "../useApi";

export function OperatorSummaryPage() {
  const { data, error, loading } = useApi(() => api.operatorSummary());
  if (loading) return <p className="muted">Loading operator summary…</p>;
  if (error) return <p className="error">{error}</p>;

  const operators = data?.operators ?? [];
  const fleetTotal = data?.fleetTotal ?? 0;

  return (
    <section>
      <div className="page-head">
        <h1>Operator Summary</h1>
        <Link to="/engines">View all engines</Link>
      </div>
      <table>
        <thead>
          <tr>
            <th>Operator</th>
            <th>Families</th>
            <th className="num">Engines</th>
          </tr>
        </thead>
        <tbody>
          {operators.length === 0 ? (
            <tr>
              <td colSpan={3} className="muted">
                No engines loaded
              </td>
            </tr>
          ) : (
            operators.map((op) => (
              <tr key={op.code}>
                <td>
                  {op.name} <span className="muted">({op.code})</span>
                </td>
                <td>
                  <div className="family-chips">
                    {op.families.map((f) => (
                      <span key={f.family} className="chip">
                        {f.family} × {f.count}
                      </span>
                    ))}
                  </div>
                </td>
                <td className="num">{op.engineCount}</td>
              </tr>
            ))
          )}
        </tbody>
        <tfoot>
          <tr>
            <td colSpan={2}>Fleet total</td>
            <td className="num">{fleetTotal}</td>
          </tr>
        </tfoot>
      </table>
    </section>
  );
}
