"""
WebSocket Manager for Real-time Notifications
Handles real-time updates for trust scores, projects, and disputes
"""

from fastapi import WebSocket, WebSocketDisconnect
from typing import Dict, List
import json
import asyncio
from datetime import datetime


class ConnectionManager:
    """Manages WebSocket connections for real-time updates"""
    
    def __init__(self):
        # Store active connections by user_id
        self.active_connections: Dict[int, List[WebSocket]] = {}
        # Store connection metadata
        self.connection_metadata: Dict[WebSocket, dict] = {}
    
    async def connect(self, websocket: WebSocket, user_id: int):
        """Accept and register a new WebSocket connection"""
        await websocket.accept()
        
        if user_id not in self.active_connections:
            self.active_connections[user_id] = []
        
        self.active_connections[user_id].append(websocket)
        self.connection_metadata[websocket] = {
            'user_id': user_id,
            'connected_at': datetime.utcnow(),
            'last_ping': datetime.utcnow()
        }
        
        print(f"✅ WebSocket connected: User {user_id}")
    
    def disconnect(self, websocket: WebSocket, user_id: int):
        """Remove a WebSocket connection"""
        if user_id in self.active_connections:
            if websocket in self.active_connections[user_id]:
                self.active_connections[user_id].remove(websocket)
            
            # Clean up empty lists
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]
        
        if websocket in self.connection_metadata:
            del self.connection_metadata[websocket]
        
        print(f"❌ WebSocket disconnected: User {user_id}")
    
    async def send_personal_message(self, message: dict, user_id: int):
        """Send message to a specific user"""
        if user_id in self.active_connections:
            disconnected = []
            
            for connection in self.active_connections[user_id]:
                try:
                    await connection.send_json(message)
                except WebSocketDisconnect:
                    disconnected.append(connection)
                except Exception as e:
                    print(f"Error sending message: {e}")
                    disconnected.append(connection)
            
            # Clean up disconnected connections
            for conn in disconnected:
                self.disconnect(conn, user_id)
    
    async def broadcast(self, message: dict):
        """Broadcast message to all connected users"""
        for user_id, connections in list(self.active_connections.items()):
            await self.send_personal_message(message, user_id)
    
    async def send_notification(self, user_id: int, notification_type: str, data: dict):
        """Send a formatted notification to a user"""
        message = {
            'type': notification_type,
            'data': data,
            'timestamp': datetime.utcnow().isoformat()
        }
        await self.send_personal_message(message, user_id)
    
    def get_active_users(self) -> List[int]:
        """Get list of currently connected user IDs"""
        return list(self.active_connections.keys())
    
    def get_connection_count(self) -> int:
        """Get total number of active connections"""
        return sum(len(conns) for conns in self.active_connections.values())
    
    async def keep_alive(self):
        """Send periodic ping to keep connections alive"""
        while True:
            for user_id, connections in list(self.active_connections.items()):
                for connection in connections:
                    try:
                        await connection.send_json({'type': 'ping', 'timestamp': datetime.utcnow().isoformat()})
                        self.connection_metadata[connection]['last_ping'] = datetime.utcnow()
                    except:
                        self.disconnect(connection, user_id)
            
            await asyncio.sleep(30)  # Ping every 30 seconds


# Global WebSocket manager instance
manager = ConnectionManager()


# Event publishers for different notification types
async def notify_trust_score_update(user_id: int, trust_score: float, change: float):
    """Notify user about trust score update"""
    await manager.send_notification(
        user_id=user_id,
        notification_type='trust_score_update',
        data={
            'trust_score': trust_score,
            'change': change,
            'message': f'Your trust score has been updated to {trust_score}'
        }
    )


async def notify_project_update(user_id: int, project_id: int, status: str, message: str):
    """Notify user about project status change"""
    await manager.send_notification(
        user_id=user_id,
        notification_type='project_update',
        data={
            'project_id': project_id,
            'status': status,
            'message': message
        }
    )


async def notify_dispute_update(user_id: int, dispute_id: int, status: str, resolution: str = None):
    """Notify user about dispute resolution"""
    await manager.send_notification(
        user_id=user_id,
        notification_type='dispute_update',
        data={
            'dispute_id': dispute_id,
            'status': status,
            'resolution': resolution,
            'message': f'Dispute #{dispute_id} status: {status}'
        }
    )


async def notify_payment_received(user_id: int, amount: float, project_id: int):
    """Notify user about payment received"""
    await manager.send_notification(
        user_id=user_id,
        notification_type='payment_received',
        data={
            'amount': amount,
            'project_id': project_id,
            'message': f'Payment of ${amount} received for project #{project_id}'
        }
    )


async def notify_new_message(user_id: int, sender: str, project_id: int, message: str):
    """Notify user about new message"""
    await manager.send_notification(
        user_id=user_id,
        notification_type='new_message',
        data={
            'sender': sender,
            'project_id': project_id,
            'preview': message[:100],
            'message': f'New message from {sender}'
        }
    )
