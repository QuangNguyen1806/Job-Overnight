"""Temporary local-only identity adapter. Replace with team's authenticated principal."""
import os
from uuid import UUID
from fastapi import Header, HTTPException, Request

def current_user_id(request: Request, x_user_id: UUID | None = Header(default=None)) -> UUID:
    if os.getenv('ALLOW_DEV_IDENTITY') != '1' or not request.client or request.client.host not in ('127.0.0.1', '::1', 'testclient'):
        raise HTTPException(503, 'Authentication integration required.')
    if x_user_id is None:
        raise HTTPException(401, 'X-User-ID required for local testing.')
    return x_user_id

def require_owner(expected: UUID, actual: UUID):
    if expected != actual:
        raise HTTPException(404, 'Resource not found.')
