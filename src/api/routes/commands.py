"""Command management routes"""

from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, HTTPException

from src.api.schemas import (
    CommandCreate, CommandResponse, CommandDetailResponse,
    CommandApprove, CommandReject, PreviewResponse
)
from src.agent.agent import AIAgent
from src.workflow.engine import WorkflowEngine, WorkflowMode

router = APIRouter(prefix="/commands", tags=["Commands"])

ai_agent = AIAgent()
workflow_engine = WorkflowEngine()


@router.post("", response_model=CommandDetailResponse)
async def create_command(command_data: CommandCreate):
    """
    Create new command from user message
    
    Flow:
    1. Parse message through AI Agent
    2. Create workflow context
    3. Return preview for confirmation
    """
    # Process through AI
    result = await ai_agent.process(
        message=command_data.message,
        website_type="wordpress",  # TODO: Get from website_id
        user_context={"preferred_workflow": command_data.workflow_mode}
    )
    
    if not result.success:
        raise HTTPException(status_code=400, detail=result.error_message)
    
    # TODO: Save to database
    
    return {
        "id": "temp-command-id",
        "user_id": "temp-user-id",
        "website_id": command_data.website_id,
        "original_message": command_data.message,
        "intent": result.intent.value if result.intent else None,
        "status": "preview",
        "workflow_mode": result.suggested_workflow,
        "created_at": "2024-01-01T00:00:00Z",
        "executed_at": None,
        "parsed_action": result.action,
        "preview_message": result.preview_message,
        "error_message": result.error_message
    }


@router.get("", response_model=List[CommandResponse])
async def list_commands(
    website_id: Optional[UUID] = None,
    status: Optional[str] = None,
    limit: int = 50,
    offset: int = 0
):
    """List commands with filters"""
    # TODO: Implement with actual database
    return []


@router.get("/{command_id}", response_model=CommandDetailResponse)
async def get_command(command_id: UUID):
    """Get command details"""
    # TODO: Implement with actual database
    raise HTTPException(status_code=404, detail="Command not found")


@router.post("/{command_id}/preview", response_model=PreviewResponse)
async def generate_preview(command_id: UUID):
    """Generate preview for command"""
    # TODO: Implement with actual database
    return {
        "id": "temp-preview-id",
        "command_id": command_id,
        "diff_content": "Sample diff content",
        "affected_items": [],
        "created_at": "2024-01-01T00:00:00Z"
    }


@router.post("/{command_id}/approve")
async def approve_command(command_id: UUID, approval: CommandApprove):
    """Approve command for execution"""
    try:
        context = await workflow_engine.approve(
            command_id=str(command_id),
            approver_id="current-user",
            comment=approval.comment
        )
        return {
            "message": "Command approved",
            "status": context.status.value,
            "current_approvals": context.current_approvals
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{command_id}/reject")
async def reject_command(command_id: UUID, rejection: CommandReject):
    """Reject command"""
    try:
        context = await workflow_engine.reject(
            command_id=str(command_id),
            rejecter_id="current-user",
            reason=rejection.reason
        )
        return {
            "message": "Command rejected",
            "status": context.status.value
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{command_id}/execute")
async def execute_command(command_id: UUID):
    """Execute approved command"""
    # TODO: Get command from database
    # TODO: Get connector from website
    # TODO: Execute through workflow engine
    return {
        "message": "Command executed",
        "status": "executed"
    }


@router.post("/{command_id}/rollback")
async def rollback_command(command_id: UUID):
    """Rollback command to previous state"""
    # TODO: Implement rollback functionality
    return {
        "message": "Rollback initiated",
        "status": "rolling_back"
    }


@router.delete("/{command_id}")
async def cancel_command(command_id: UUID):
    """Cancel pending command"""
    try:
        context = await workflow_engine.cancel(str(command_id))
        return {
            "message": "Command cancelled",
            "status": context.status.value
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))