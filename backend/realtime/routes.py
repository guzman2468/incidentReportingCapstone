"""@file backend/realtime/routes.py
@package backend.realtime.routes
Authenticates incident WebSocket clients and keeps their real-time connections open.
"""

import asyncio
from uuid import UUID

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy import text

from backend.core.security import SESSION_COOKIE, get_session_email
from backend.database import SessionLocal
from backend.realtime.connection_manager import ConnectedUser, ConnectionManager


## @var GET_REALTIME_USER_QUERY
## Retrieves realtime user data used by the backend incident workflow.
GET_REALTIME_USER_QUERY = text(
    """
    SELECT id, email, role
    FROM public.users
    WHERE email = :email
      AND is_active = true
    """
)


router = APIRouter(prefix="/api/realtime", tags=["realtime"])
connection_manager = ConnectionManager()


def get_authenticated_websocket_user(websocket: WebSocket) -> ConnectedUser | None:
    """
    Resolve the active user from the existing signed session cookie.
    @param websocket Authenticated WebSocket connection.

    @return The authenticated WebSocket user, or ``None`` when authentication fails.
    """

    session_token = websocket.cookies.get(SESSION_COOKIE)
    email = get_session_email(session_token)
    if email is None:
        return None

    with SessionLocal() as db:
        row = db.execute(
            GET_REALTIME_USER_QUERY,
            {"email": email},
        ).mappings().one_or_none()

    if row is None:
        return None

    return ConnectedUser(
        user_id=UUID(str(row["id"])),
        email=str(row["email"]),
        role=str(row["role"]),
    )


@router.websocket("/incidents")
async def incident_realtime(websocket: WebSocket) -> None:
    """
    Keep an authenticated incident-update WebSocket connection open.
    @param websocket Authenticated WebSocket connection.

    @return None.
    """

    user = await asyncio.to_thread(
        get_authenticated_websocket_user,
        websocket,
    )
    if user is None:
        await websocket.close(code=1008, reason="Authentication required")
        return

    await connection_manager.connect(websocket, user)

    try:
        while True:
            message = await websocket.receive()

            if message["type"] == "websocket.disconnect":
                break
    except WebSocketDisconnect:
        pass
    except Exception:
        raise
    finally:
        connection_manager.disconnect(websocket)
