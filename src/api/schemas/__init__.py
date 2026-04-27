"""Pydantic schemas for API requests and responses"""

from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from uuid import UUID


# ============ User Schemas ============

class UserCreate(BaseModel):
    """Create user request"""
    line_user_id: str
    email: Optional[str] = None
    name: Optional[str] = None
    role: str = "member"
    organization_id: Optional[UUID] = None


class UserResponse(BaseModel):
    """User response"""
    id: UUID
    line_user_id: str
    email: Optional[str]
    name: Optional[str]
    role: str
    created_at: datetime

    class Config:
        from_attributes = True


# ============ Website Schemas ============

class WebsiteCreate(BaseModel):
    """Create website connection"""
    name: str
    website_type: str = Field(..., pattern="^(wordpress|shopify|static|custom)$")
    credentials: Dict[str, Any]  # Will be encrypted
    settings: Optional[Dict[str, Any]] = None
    default_workflow: str = "confirm"


class WebsiteUpdate(BaseModel):
    """Update website"""
    name: Optional[str] = None
    credentials: Optional[Dict[str, Any]] = None
    settings: Optional[Dict[str, Any]] = None
    default_workflow: Optional[str] = None
    is_active: Optional[bool] = None


class WebsiteResponse(BaseModel):
    """Website response"""
    id: UUID
    name: str
    website_type: str
    settings: Dict[str, Any]
    default_workflow: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class WebsiteTestResponse(BaseModel):
    """Website connection test result"""
    success: bool
    message: str
    details: Optional[Dict[str, Any]] = None


# ============ Command Schemas ============

class CommandCreate(BaseModel):
    """Create command request"""
    message: str
    website_id: UUID
    workflow_mode: Optional[str] = "confirm"


class CommandResponse(BaseModel):
    """Command response"""
    id: UUID
    user_id: UUID
    website_id: UUID
    original_message: str
    intent: Optional[str]
    status: str
    workflow_mode: Optional[str]
    created_at: datetime
    executed_at: Optional[datetime]

    class Config:
        from_attributes = True


class CommandDetailResponse(CommandResponse):
    """Command detail with preview"""
    parsed_action: Optional[Dict[str, Any]] = None
    preview_message: Optional[str] = None
    error_message: Optional[str] = None


class CommandApprove(BaseModel):
    """Approve command request"""
    comment: Optional[str] = None


class CommandReject(BaseModel):
    """Reject command request"""
    reason: Optional[str] = None


# ============ Preview Schemas ============

class PreviewResponse(BaseModel):
    """Preview response"""
    id: UUID
    command_id: UUID
    diff_content: Optional[str]
    affected_items: List[Dict[str, Any]]
    created_at: datetime

    class Config:
        from_attributes = True


# ============ Approval Schemas ============

class ApprovalResponse(BaseModel):
    """Approval response"""
    id: UUID
    command_id: UUID
    user_id: UUID
    action: str
    comment: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


# ============ Audit Schemas ============

class AuditLogResponse(BaseModel):
    """Audit log response"""
    id: UUID
    organization_id: Optional[UUID]
    user_id: Optional[str]
    action: str
    target_type: Optional[str]
    target_id: Optional[str]
    details: Dict[str, Any]
    ip_address: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


# ============ Analytics Schemas ============

class AnalyticsResponse(BaseModel):
    """Analytics response"""
    total_commands: int
    commands_by_status: Dict[str, int]
    commands_by_intent: Dict[str, int]
    recent_commands: List[CommandResponse]


# ============ Workflow Schemas ============

class WorkflowPreferenceUpdate(BaseModel):
    """Update workflow preference"""
    workflow_mode: str = Field(..., pattern="^(auto|confirm|review|multi_approver)$")
    notification_settings: Optional[Dict[str, Any]] = None


class WorkflowStatusResponse(BaseModel):
    """Workflow status"""
    mode: str
    current_status: str
    required_approvals: int
    current_approvals: int
    pending_commands: int


# ============ LINE Schemas ============

class LINEWebhookRequest(BaseModel):
    """LINE webhook request (for testing)"""
    events: List[Dict[str, Any]]


class LINERichMenuCreate(BaseModel):
    """Create rich menu request"""
    name: str
    chat_bar_text: str
    areas: List[Dict[str, Any]]


class LINERichMenuResponse(BaseModel):
    """Rich menu response"""
    rich_menu_id: str
    linked_user_id: Optional[str] = None