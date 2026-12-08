from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict[str, str]:
    """Liveness probe for the ALB and CI. Must never touch the database."""
    return {"status": "ok"}
