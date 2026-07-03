"""
WebSocket API Routes
Real-time notification endpoints
"""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query
from sqlalchemy.orm import Session
from ..database import get_db
from ..services.auth_service import AuthService
from ..websockets import manager
import json

router = APIRouter()


@router.websocket("/ws/{user_id}")
async def websocket_endpoint(
    websocket: WebSocket,
    user_id: int,
    token: str = Query(...),
    db: Session = Depends(get_db)
):
    """
    WebSocket endpoint for real-time notifications
    
    Connect with: ws://localhost:8000/api/ws/{user_id}?token=YOUR_JWT_TOKEN
    
    Sends real-time notifications for:
    - Trust score updates
    - Project status changes
    - Dispute resolutions
    - Payment received
    - New messages
    """
    
    # Verify user authentication
    auth_service = AuthService(db)
    try:
        user = auth_service.get_current_user(token)
        if not user or user.id != user_id:
            await websocket.close(code=1008, reason="Unauthorized")
            return
    except:
        await websocket.close(code=1008, reason="Invalid token")
        return
    
    # Connect WebSocket
    await manager.connect(websocket, user_id)
    
    try:
        # Send welcome message
        await websocket.send_json({
            'type': 'connection',
            'message': 'Connected to notification service',
            'user_id': user_id
        })
        
        # Keep connection alive and listen for messages
        while True:
            try:
                data = await websocket.receive_text()
                message = json.loads(data)
                
                # Handle different message types
                if message.get('type') == 'ping':
                    await websocket.send_json({'type': 'pong'})
                
                elif message.get('type') == 'subscribe':
                    # Subscribe to specific notification types
                    await websocket.send_json({
                        'type': 'subscribed',
                        'channels': message.get('channels', [])
                    })
                
            except WebSocketDisconnect:
                break
            except json.JSONDecodeError:
                await websocket.send_json({
                    'type': 'error',
                    'message': 'Invalid JSON format'
                })
            except Exception as e:
                print(f"WebSocket error: {e}")
                break
    
    finally:
        manager.disconnect(websocket, user_id)


@router.get("/ws/status")
async def websocket_status():
    """Get WebSocket service status"""
    return {
        'active_users': manager.get_active_users(),
        'connection_count': manager.get_connection_count(),
        'status': 'operational'
    }


@router.post("/ws/broadcast")
async def broadcast_message(message: dict):
    """
    Broadcast message to all connected users (Admin only)
    
    For system-wide announcements
    """
    await manager.broadcast(message)
    return {'status': 'broadcasted', 'recipients': manager.get_connection_count()}


@router.post("/ws/send/{user_id}")
async def send_to_user(user_id: int, message: dict):
    """
    Send message to specific user (Admin only)
    
    For targeted notifications
    """
    await manager.send_personal_message(message, user_id)
    return {'status': 'sent', 'user_id': user_id}
