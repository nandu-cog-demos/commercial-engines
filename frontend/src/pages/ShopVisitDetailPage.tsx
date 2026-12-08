import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, ApiError, ShopVisit } from "../api";
import { useApi } from "../useApi";

function releaseLine(v: ShopVisit): string | null {
  if (!v.releasedAt || !v.releasedBy) return null;
  const [day, time] = v.releasedAt.split("T");
  return `Released ${day} ${time.slice(0, 5)} UTC by ${v.releasedBy}`;
}

type CopyState =
  | { kind: "idle" }
  | { kind: "copying" }
  | { kind: "copied" }
  | { kind: "failed"; summary: string | null };

function HandoffCopy({ visitId }: { visitId: number }) {
  const [state, setState] = useState<CopyState>({ kind: "idle" });

  async function copy() {
    setState({ kind: "copying" });
    let summary: string | null = null;
    try {
      summary = (await api.shopVisitHandoffSummary(visitId)).summary;
      await navigator.clipboard.writeText(summary);
      setState({ kind: "copied" });
    } catch {
      setState({ kind: "failed", summary });
    }
  }

  return (
    <div className="handoff">
      <button type="button" onClick={copy} disabled={state.kind === "copying"}>
        Copy handoff summary
      </button>
      <span role="status" aria-live="polite" className="handoff-status">
        {state.kind === "copied" && "Handoff summary copied"}
        {state.kind === "failed" && "Couldn't copy"}
      </span>
      {state.kind === "failed" && state.summary && (
        <textarea
          className="handoff-fallback"
          aria-label="Handoff summary"
          readOnly
          rows={state.summary.split("\n").length}
          value={state.summary}
          onFocus={(e) => e.currentTarget.select()}
        />
      )}
    </div>
  );
}

export function ShopVisitDetailPage() {
  const { id } = useParams();
  const visitId = Number(id);
  const isNumericId = /^\d+$/.test(id ?? "") && Number.isSafeInteger(visitId);
  const visit = useApi(
    () => (isNumericId ? api.shopVisit(visitId) : Promise.reject(new ApiError(404, null))),
    [id],
  );

  const backLink = (
    <p>
      <Link to="/shop-visits">← Shop Visits</Link>
    </p>
  );

  if (visit.loading) {
    return (
      <section>
        {backLink}
        <p className="muted">Loading shop visit…</p>
      </section>
    );
  }
  if (visit.errorStatus === 404) {
    return (
      <section>
        {backLink}
        <h1>Shop visit not found</h1>
        <p className="muted">No shop visit matches “{id}”.</p>
      </section>
    );
  }
  if (visit.error || !visit.data) {
    return (
      <section>
        {backLink}
        <p className="error">{visit.error ?? "Shop visit unavailable"}</p>
      </section>
    );
  }

  const v = visit.data;
  const released = releaseLine(v);

  return (
    <section>
      {backLink}
      <div className="page-head">
        <h1>{v.workscope}</h1>
        <span className="chip">{v.status}</span>
      </div>
      <p className="muted">
        Shop visit at {v.shop} for <Link to={`/engines/${v.engineId}`}>{v.engineSerial}</Link>
      </p>
      <dl className="facts">
        <div>
          <dt>Engine</dt>
          <dd>
            <Link to={`/engines/${v.engineId}`}>{v.engineSerial}</Link>
          </dd>
        </div>
        <div>
          <dt>Shop</dt>
          <dd>{v.shop}</dd>
        </div>
        <div>
          <dt>Work scope</dt>
          <dd>{v.workscope}</dd>
        </div>
        <div>
          <dt>Inducted</dt>
          <dd>{v.inductedOn}</dd>
        </div>
        <div>
          <dt>Status</dt>
          <dd>{v.status}</dd>
        </div>
      </dl>
      {released && <p className="release-line">{released}</p>}
      <HandoffCopy visitId={v.id} />
    </section>
  );
}
