
from contextvars import ContextVar

import uvicorn
from starlette.responses import JSONResponse

from mcp.server.fastmcp import FastMCP

from app.auth import authenticate
from app.service import (
    search_knowledge,
    get_document_section,
    list_sources,
)

# Holds the authenticated team for the current HTTP request.
current_team = ContextVar("current_team", default=None)

mcp = FastMCP(
    "Secure Knowledge Assistant",
    host="0.0.0.0",
    port=8001,
    stateless_http=True,
)


class AuthorizationMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = dict(scope.get("headers", []))
        authorization = headers.get(b"authorization", b"").decode()

        try:
            team = authenticate(authorization)
        except Exception:
            response = JSONResponse(
                {"detail": "Unauthorized"},
                status_code=401,
            )
            await response(scope, receive, send)
            return

        token = current_team.set(team)

        try:
            await self.app(scope, receive, send)
        finally:
            current_team.reset(token)


def get_team():
    team = current_team.get()
    if team is None:
        raise ValueError("Unauthorized")
    return team


@mcp.tool(name="search_knowledge")
def search_knowledge_tool(query: str, k: int = 5):
    """Search documents visible to the authenticated employee."""
    return search_knowledge(query, get_team(), k)


@mcp.tool(name="get_document_section")
def get_document_section_tool(doc_id: str, section: str):
    """Get an accessible company document section."""
    return get_document_section(doc_id, section, get_team())


@mcp.tool(name="list_sources")
def list_sources_tool():
    """List document sources visible to an employee."""
    return list_sources(get_team())


if __name__ == "__main__":
    app = AuthorizationMiddleware(mcp.streamable_http_app())
    uvicorn.run(app, host="0.0.0.0", port=8001)
