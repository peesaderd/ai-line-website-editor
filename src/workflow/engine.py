"""Workflow Engine - Handles different workflow modes"""

from enum import Enum
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field
from datetime import datetime
import uuid

from src.connectors.base import BaseConnector, ConnectorResult


class WorkflowMode(Enum):
    """Available workflow modes"""
    AUTO = "auto"          # Execute immediately
    CONFIRM = "confirm"    # User confirms before execution
    REVIEW = "review"      # Review in UI before approval
    MULTI_APPROVER = "multi_approver"  # Multiple approvers


class CommandStatus(Enum):
    """Command execution status"""
    PENDING = "pending"
    PREVIEW = "preview"
    APPROVED = "approved"
    EXECUTED = "executed"
    REJECTED = "rejected"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class WorkflowContext:
    """Context for workflow execution"""
    command_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str = ""
    website_id: str = ""
    intent: str = ""
    action: Dict[str, Any] = field(default_factory=dict)
    preview_message: str = ""
    mode: WorkflowMode = WorkflowMode.CONFIRM
    status: CommandStatus = CommandStatus.PENDING
    required_approvals: int = 1
    current_approvals: int = 0
    approvers: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)


class WorkflowEngine:
    """
    Workflow Engine manages command execution flow
    
    Modes:
    1. AUTO - Execute immediately after AI processing
    2. CONFIRM - Wait for user confirmation
    3. REVIEW - Show preview, wait for UI review
    4. MULTI_APPROVER - Require multiple approvals
    """

    def __init__(self):
        self._contexts: Dict[str, WorkflowContext] = {}

    async def create_context(
        self,
        user_id: str,
        website_id: str,
        intent: str,
        action: Dict[str, Any],
        preview_message: str,
        mode: WorkflowMode = WorkflowMode.CONFIRM
    ) -> WorkflowContext:
        """Create new workflow context"""
        context = WorkflowContext(
            user_id=user_id,
            website_id=website_id,
            intent=intent,
            action=action,
            preview_message=preview_message,
            mode=mode
        )

        # Set required approvals based on mode
        if mode == WorkflowMode.MULTI_APPROVER:
            context.required_approvals = 2  # Default 2 approvers

        self._contexts[context.command_id] = context
        return context

    async def process(
        self,
        context: WorkflowContext,
        connector: BaseConnector
    ) -> ConnectorResult:
        """Process command through workflow"""
        
        # Check if can proceed
        if not self._can_proceed(context):
            return ConnectorResult(
                success=False,
                error_message="Cannot proceed: requirements not met"
            )

        # Execute based on action type
        result = await self._execute_action(context, connector)

        if result.success:
            context.status = CommandStatus.EXECUTED
            context.updated_at = datetime.utcnow()

        return result

    async def approve(
        self,
        command_id: str,
        approver_id: str,
        comment: Optional[str] = None
    ) -> WorkflowContext:
        """Approve a pending command"""
        context = self._contexts.get(command_id)
        if not context:
            raise ValueError(f"Command {command_id} not found")

        if context.status not in [CommandStatus.PENDING, CommandStatus.PREVIEW]:
            raise ValueError(f"Cannot approve command in status: {context.status}")

        if approver_id in context.approvers:
            raise ValueError("Already approved by this user")

        context.approvers.append(approver_id)
        context.current_approvals += 1
        context.updated_at = datetime.utcnow()

        # Check if enough approvals
        if context.current_approvals >= context.required_approvals:
            context.status = CommandStatus.APPROVED

        return context

    async def reject(
        self,
        command_id: str,
        rejecter_id: str,
        reason: Optional[str] = None
    ) -> WorkflowContext:
        """Reject a pending command"""
        context = self._contexts.get(command_id)
        if not context:
            raise ValueError(f"Command {command_id} not found")

        context.status = CommandStatus.REJECTED
        context.metadata["reject_reason"] = reason
        context.metadata["rejecter_id"] = rejecter_id
        context.updated_at = datetime.utcnow()

        return context

    async def cancel(self, command_id: str) -> WorkflowContext:
        """Cancel a pending command"""
        context = self._contexts.get(command_id)
        if not context:
            raise ValueError(f"Command {command_id} not found")

        context.status = CommandStatus.CANCELLED
        context.updated_at = datetime.utcnow()

        return context

    def get_context(self, command_id: str) -> Optional[WorkflowContext]:
        """Get workflow context"""
        return self._contexts.get(command_id)

    def _can_proceed(self, context: WorkflowContext) -> bool:
        """Check if can proceed to execution"""
        if context.mode == WorkflowMode.AUTO:
            return True

        if context.mode == WorkflowMode.CONFIRM:
            return context.status == CommandStatus.APPROVED

        if context.mode in [WorkflowMode.REVIEW, WorkflowMode.MULTI_APPROVER]:
            return (
                context.status == CommandStatus.APPROVED and
                context.current_approvals >= context.required_approvals
            )

        return False

    async def _execute_action(
        self,
        context: WorkflowContext,
        connector: BaseConnector
    ) -> ConnectorResult:
        """Execute the actual action"""
        action_type = context.action.get("type", "")
        action_data = context.action.get("params", {})

        try:
            # Update content
            if "UPDATE" in action_type:
                content_type = self._get_content_type(action_data)
                content_id = action_data.get("content_id")
                
                update_data = {
                    "title": context.action.get("new_value"),
                }
                if context.action.get("content"):
                    update_data["content"] = context.action["content"]

                return await connector.update_content(
                    content_type,
                    content_id,
                    update_data
                )

            # Create content
            elif "CREATE" in action_type:
                content_type = self._get_content_type(action_data)
                create_data = {
                    "title": context.action.get("new_value"),
                    "status": "publish"
                }
                if context.action.get("content"):
                    create_data["content"] = context.action["content"]

                return await connector.create_content(content_type, create_data)

            # Delete content
            elif "DELETE" in action_type:
                content_type = self._get_content_type(action_data)
                content_id = action_data.get("content_id")
                
                return await connector.delete_content(content_type, content_id)

            # Image upload
            elif "UPLOAD" in action_type:
                file_data = context.action.get("file_data")
                filename = context.action.get("filename", "image.jpg")
                mime_type = context.action.get("mime_type", "image/jpeg")
                
                return await connector.upload_media(file_data, filename, mime_type)

            else:
                return ConnectorResult(
                    success=False,
                    error_message=f"Unknown action type: {action_type}"
                )

        except Exception as e:
            return ConnectorResult(
                success=False,
                error_message=str(e)
            )

    def _get_content_type(self, action_data: Dict[str, Any]):
        """Get content type from action data"""
        from src.connectors.base import ContentType
        
        type_map = {
            "post": ContentType.POST,
            "page": ContentType.PAGE,
            "product": ContentType.PRODUCT,
            "image": ContentType.IMAGE,
            "media": ContentType.IMAGE,
        }
        
        content_type_str = action_data.get("content_type", "post").lower()
        return type_map.get(content_type_str, ContentType.POST)

    def get_mode_from_string(self, mode_str: str) -> WorkflowMode:
        """Convert string to WorkflowMode"""
        mode_map = {
            "auto": WorkflowMode.AUTO,
            "automatic": WorkflowMode.AUTO,
            "confirm": WorkflowMode.CONFIRM,
            "confirmation": WorkflowMode.CONFIRM,
            "review": WorkflowMode.REVIEW,
            "multi": WorkflowMode.MULTI_APPROVER,
            "multi_approver": WorkflowMode.MULTI_APPROVER,
        }
        return mode_map.get(mode_str.lower(), WorkflowMode.CONFIRM)