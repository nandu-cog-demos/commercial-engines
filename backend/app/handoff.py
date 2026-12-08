from . import models


def build_handoff_summary(visit: models.ShopVisit) -> str:
    lines = [
        f"Shop visit handoff: {visit.engine.serial}",
        f"Shop: {visit.shop}",
        f"Work scope: {visit.workscope}",
        f"Inducted: {visit.inducted_on.isoformat()}",
        f"Status: {visit.status.value}",
    ]
    if visit.released_at is not None and visit.released_by:
        lines.append(
            f"Released: {visit.released_at:%Y-%m-%d %H:%M} UTC by {visit.released_by}"
        )
    return "\n".join(lines)
