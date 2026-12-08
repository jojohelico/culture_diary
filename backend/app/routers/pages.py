from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.templating import render

router = APIRouter(include_in_schema=False)


@router.get("/", response_class=HTMLResponse)
def home(request: Request) -> HTMLResponse:
    """Temporary landing page showing the layout. Becomes a redirect to /calendar in T2.2."""
    return render(request, "pages/home.html")
