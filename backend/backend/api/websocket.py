"""WebSocket endpoint for real-time notifications."""

import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from backend.services.notification import manager

logger = logging.getLogger(__name__)
router = APIRouter()


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket) -> None:
    await manager.connect(websocket)
    try:
        while True:
            # Keep the connection alive; ignore incoming messages.
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
