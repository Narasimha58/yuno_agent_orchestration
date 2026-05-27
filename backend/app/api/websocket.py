from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from app.core.ws_manager import ws_manager
import logging

logger = logging.getLogger(__name__)
router = APIRouter()


@router.websocket("/live")
async def websocket_live(websocket: WebSocket):
    """Global live-updates stream."""
    await ws_manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            # Client can send pings or subscribe to specific executions
            if data.startswith("subscribe:"):
                execution_id = data.split(":", 1)[1]
                ws_manager.execution_connections.setdefault(execution_id, []).append(websocket)
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)


@router.websocket("/execution/{execution_id}")
async def websocket_execution(websocket: WebSocket, execution_id: str):
    """Stream updates for a specific execution."""
    await ws_manager.connect(websocket, execution_id=execution_id)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket, execution_id=execution_id)
