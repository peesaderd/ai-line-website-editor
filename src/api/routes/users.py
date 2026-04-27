"""User management routes"""

from typing import List
from uuid import UUID
from fastapi import APIRouter, HTTPException, Depends

from src.api.schemas import UserCreate, UserResponse, WorkflowPreferenceUpdate, WorkflowStatusResponse
from src.models.database import User, db

router = APIRouter(prefix="/users", tags=["Users"])


@router.post("", response_model=UserResponse)
async def create_user(user_data: UserCreate):
    """Create new user"""
    # TODO: Implement with actual database
    return {
        "id": "temp-uuid",
        "line_user_id": user_data.line_user_id,
        "email": user_data.email,
        "name": user_data.name,
        "role": user_data.role,
        "created_at": "2024-01-01T00:00:00Z"
    }


@router.get("", response_model=List[UserResponse])
async def list_users(organization_id: UUID = None):
    """List all users"""
    # TODO: Implement with actual database
    return []


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(user_id: UUID):
    """Get user by ID"""
    # TODO: Implement with actual database
    raise HTTPException(status_code=404, detail="User not found")


@router.put("/{user_id}")
async def update_user(user_id: UUID, user_data: UserCreate):
    """Update user"""
    # TODO: Implement with actual database
    return {"message": "User updated"}


@router.delete("/{user_id}")
async def delete_user(user_id: UUID):
    """Delete user"""
    # TODO: Implement with actual database
    return {"message": "User deleted"}


@router.get("/{user_id}/workflow-preference/{website_id}", response_model=WorkflowStatusResponse)
async def get_workflow_preference(user_id: UUID, website_id: UUID):
    """Get user's workflow preference for a website"""
    # TODO: Implement with actual database
    return {
        "mode": "confirm",
        "current_status": "pending",
        "required_approvals": 1,
        "current_approvals": 0,
        "pending_commands": 0
    }


@router.put("/{user_id}/workflow-preference/{website_id}")
async def update_workflow_preference(
    user_id: UUID,
    website_id: UUID,
    preference: WorkflowPreferenceUpdate
):
    """Update user's workflow preference"""
    # TODO: Implement with actual database
    return {"message": "Workflow preference updated"}