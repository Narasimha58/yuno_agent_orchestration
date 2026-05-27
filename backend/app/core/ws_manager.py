"""
WebSocket connection manager — broadcasts real-time events to the UI.
"""
import json
import logging
from typing import Dict, List
from fastapi import WebSocket

logger = logging.getLogger(__name__)


class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []
        self.execution_connections: Dict[str, List[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, execution_id: str = None):
        await websocket.accept()
        self.active_connections.append(websocket)
        if execution_id:
            if execution_id not in self.execution_connections:
                self.execution_connections[execution_id] = []
            self.execution_connections[execution_id].append(websocket)

    def disconnect(self, websocket: WebSocket, execution_id: str = None):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        if execution_id and execution_id in self.execution_connections:
            if websocket in self.execution_connections[execution_id]:
                self.execution_connections[execution_id].remove(websocket)

    async def broadcast(self, event_type: str, data: dict):
        """Broadcast to all connected clients."""
        message = json.dumps({"type": event_type, "data": data})
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except Exception:
                disconnected.append(connection)
        for conn in disconnected:
            self.active_connections.remove(conn)

    async def send_to_execution(self, execution_id: str, event_type: str, data: dict):
        """Send to clients watching a specific execution."""
        message = json.dumps({"type": event_type, "data": data})
        if execution_id in self.execution_connections:
            disconnected = []
            for connection in self.execution_connections[execution_id]:
                try:
                    await connection.send_text(message)
                except Exception:
                    disconnected.append(connection)
            for conn in disconnected:
                self.execution_connections[execution_id].remove(conn)


ws_manager = ConnectionManager()
