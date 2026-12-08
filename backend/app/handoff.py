from . import models


def _one_line(value: str) -> str:
    return " ".join(value.split())


def build_handoff_summary(visit: models.ShopVisit) -> str:
    lines = [
        f"Shop visit handoff: {_one_line(visit.engine.serial)}",
        f"Shop: {_one_line(visit.shop)}",
        f"Work scope: {_one_line(visit.workscope)}",
        f"Inducted: {visit.inducted_on.isoformat()}",
        f"Status: {visit.status.value}",
    ]
    if visit.released_at is not None and visit.released_by:
        lines.append(
            f"Released: {visit.released_at:%Y-%m-%d %H:%M} UTC by {_one_line(visit.released_by)}"
        )
    return "\n".join(lines)
