"""Database models for AI LINE Website Editor"""

from datetime import datetime
from typing import Optional, List, Dict, Any
from uuid import uuid4
from sqlalchemy import (
    Column, String, Text, Boolean, DateTime, ForeignKey,
    Enum, Index, JSON
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


def generate_uuid():
    return str(uuid4())


class Organization(Base):
    """Organization/Tenant"""
    __tablename__ = "organizations"

    id = Column(UUID(as_uuid=False), primary_key=True, default=generate_uuid)
    name = Column(String(255), nullable=False)
    plan = Column(String(50), default="starter")
    settings = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)

    users = relationship("User", back_populates="organization")
    websites = relationship("Website", back_populates="organization")
    audit_logs = relationship("AuditLog", back_populates="organization")


class User(Base):
    """User who interacts via LINE"""
    __tablename__ = "users"

    id = Column(UUID(as_uuid=False), primary_key=True, default=generate_uuid)
    organization_id = Column(UUID(as_uuid=False), ForeignKey("organizations.id"))
    line_user_id = Column(String(255), unique=True, nullable=False)
    email = Column(String(255), nullable=True)
    name = Column(String(255), nullable=True)
    role = Column(String(50), default="member")  # admin, manager, member
    permissions = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)

    organization = relationship("Organization", back_populates="users")
    commands = relationship("Command", back_populates="user")
    approvals = relationship("Approval", back_populates="user")
    workflow_preferences = relationship("UserWorkflowPreference", back_populates="user")


class Website(Base):
    """Website connection configuration"""
    __tablename__ = "websites"

    id = Column(UUID(as_uuid=False), primary_key=True, default=generate_uuid)
    organization_id = Column(UUID(as_uuid=False), ForeignKey("organizations.id"))
    name = Column(String(255), nullable=False)
    website_type = Column(String(50), nullable=False)  # wordpress, shopify, static, custom
    credentials = Column(Text, nullable=False)  # Encrypted JSON
    settings = Column(JSON, default=dict)
    default_workflow = Column(String(50), default="confirm")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    organization = relationship("Organization", back_populates="websites")
    commands = relationship("Command", back_populates="website")
    snapshots = relationship("Snapshot", back_populates="website")
    workflow_preferences = relationship("UserWorkflowPreference", back_populates="website")


class UserWorkflowPreference(Base):
    """Per-user workflow preference per website"""
    __tablename__ = "user_workflow_preferences"

    id = Column(UUID(as_uuid=False), primary_key=True, default=generate_uuid)
    user_id = Column(UUID(as_uuid=False), ForeignKey("users.id"))
    website_id = Column(UUID(as_uuid=False), ForeignKey("websites.id"))
    workflow_mode = Column(String(50), default="confirm")
    notification_settings = Column(JSON, default=dict)

    user = relationship("User", back_populates="workflow_preferences")
    website = relationship("Website", back_populates="workflow_preferences")


class Command(Base):
    """User command/action"""
    __tablename__ = "commands"

    id = Column(UUID(as_uuid=False), primary_key=True, default=generate_uuid)
    user_id = Column(UUID(as_uuid=False), ForeignKey("users.id"))
    website_id = Column(UUID(as_uuid=False), ForeignKey("websites.id"))
    original_message = Column(Text, nullable=False)
    intent = Column(String(100), nullable=True)
    parsed_action = Column(JSON, nullable=True)
    status = Column(String(50), default="pending")  # pending, preview, approved, executed, rejected, failed
    workflow_mode = Column(String(50), nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    executed_at = Column(DateTime, nullable=True)

    user = relationship("User", back_populates="commands")
    website = relationship("Website", back_populates="commands")
    preview = relationship("Preview", back_populates="command", uselist=False)
    approvals = relationship("Approval", back_populates="command")


class Preview(Base):
    """Command preview/diff"""
    __tablename__ = "previews"

    id = Column(UUID(as_uuid=False), primary_key=True, default=generate_uuid)
    command_id = Column(UUID(as_uuid=False), ForeignKey("commands.id"), unique=True)
    diff_content = Column(Text, nullable=True)
    affected_items = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)

    command = relationship("Command", back_populates="preview")


class Approval(Base):
    """Approval record"""
    __tablename__ = "approvals"

    id = Column(UUID(as_uuid=False), primary_key=True, default=generate_uuid)
    command_id = Column(UUID(as_uuid=False), ForeignKey("commands.id"))
    user_id = Column(UUID(as_uuid=False), ForeignKey("users.id"))
    action = Column(String(50), nullable=False)  # approve, reject, request_change
    comment = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    command = relationship("Command", back_populates="approvals")
    user = relationship("User", back_populates="approvals")


class AuditLog(Base):
    """Audit trail for all actions"""
    __tablename__ = "audit_logs"

    id = Column(UUID(as_uuid=False), primary_key=True, default=generate_uuid)
    organization_id = Column(UUID(as_uuid=False), ForeignKey("organizations.id"))
    user_id = Column(String(255), nullable=True)
    action = Column(String(100), nullable=False)
    target_type = Column(String(50), nullable=True)
    target_id = Column(String(255), nullable=True)
    details = Column(JSON, default=dict)
    ip_address = Column(String(45), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    organization = relationship("Organization", back_populates="audit_logs")

    __table_args__ = (
        Index("idx_audit_org_created", "organization_id", "created_at"),
        Index("idx_audit_action", "action"),
    )


class Snapshot(Base):
    """Content snapshot for rollback"""
    __tablename__ = "snapshots"

    id = Column(UUID(as_uuid=False), primary_key=True, default=generate_uuid)
    website_id = Column(UUID(as_uuid=False), ForeignKey("websites.id"))
    content_type = Column(String(50), nullable=True)
    content_id = Column(String(255), nullable=True)
    content_before = Column(JSON, nullable=False)
    content_after = Column(JSON, nullable=True)
    command_id = Column(UUID(as_uuid=False), ForeignKey("commands.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    website = relationship("Website", back_populates="snapshots")


class RateLimit(Base):
    """Rate limiting tracking"""
    __tablename__ = "rate_limits"

    id = Column(UUID(as_uuid=False), primary_key=True, default=generate_uuid)
    user_id = Column(String(255), nullable=False)
    endpoint = Column(String(255), nullable=False)
    count = Column(String(10), default=0)
    window_start = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index("idx_rate_user_endpoint", "user_id", "endpoint"),
    )