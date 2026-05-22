"""
ZEUS SAAS - SQLAlchemy Models
Complete database schema - SQLite Compatible
"""
import uuid
from datetime import datetime
from sqlalchemy import (
    Column, String, DateTime, Text, Boolean, Integer,
    ForeignKey, UniqueConstraint
)
from sqlalchemy.types import TypeDecorator, CHAR
from database import Base


class GUID(TypeDecorator):
    """Platform-independent GUID type. Uses CHAR(36), stores UUID as string."""
    impl = CHAR(36)
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return value
        elif isinstance(value, uuid.UUID):
            return str(value)
        else:
            return str(uuid.UUID(value))

    def process_result_value(self, value, dialect):
        if value is None:
            return value
        return uuid.UUID(value)


class Profile(Base):
    __tablename__ = "profiles"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    full_name = Column(Text)
    avatar_url = Column(Text)
    role = Column(Text, default='standard_user', nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class Instance(Base):
    __tablename__ = "instances"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    name = Column(Text, nullable=False)
    subdomain = Column(Text, unique=True, default=None)
    api_type = Column(Text, default='open_source', nullable=False)
    whatsapp_status = Column(Text, default='disconnected', nullable=False)
    whatsapp_instance_key = Column(Text, unique=True, nullable=False)
    ai_system_prompt = Column(Text, default='Você é o Zeus, um assistente virtual inteligente.', nullable=False)
    meta_access_token = Column(Text, default=None)
    meta_phone_number_id = Column(Text, default=None)
    meta_waba_id = Column(Text, default=None)
    meta_webhook_verify_token = Column(Text, default=None)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class InstanceUser(Base):
    __tablename__ = "instance_users"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    instance_id = Column(GUID(), ForeignKey("instances.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(GUID(), ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False)
    role = Column(Text, default='agent', nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (UniqueConstraint('instance_id', 'user_id', name='uq_instance_user'),)


class InstanceApiKey(Base):
    __tablename__ = "instance_api_keys"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    instance_id = Column(GUID(), ForeignKey("instances.id", ondelete="CASCADE"), nullable=False)
    key_token = Column(Text, unique=True, nullable=False)
    name = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    instance_id = Column(GUID(), ForeignKey("instances.id", ondelete="CASCADE"), nullable=False)
    customer_jid = Column(Text, nullable=False)
    customer_name = Column(Text, default='Contacto WhatsApp', nullable=False)
    status = Column(Text, default='ia_active', nullable=False)
    assigned_agent_id = Column(GUID(), ForeignKey("profiles.id", ondelete="SET NULL"), default=None)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (UniqueConstraint('instance_id', 'customer_jid', name='uq_instance_conversation'),)


class Message(Base):
    __tablename__ = "messages"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    conversation_id = Column(GUID(), ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False)
    instance_id = Column(GUID(), ForeignKey("instances.id", ondelete="CASCADE"), nullable=False)
    message_id_whatsapp = Column(Text, nullable=False)
    sender_type = Column(Text, nullable=False)
    agent_id = Column(GUID(), ForeignKey("profiles.id", ondelete="SET NULL"), default=None)
    content = Column(Text, nullable=False)
    media_url = Column(Text, default=None)
    media_type = Column(Text, default='text', nullable=False)
    mime_type = Column(Text, default=None)
    file_name = Column(Text, default=None)
    is_deleted = Column(Boolean, default=False, nullable=False)
    was_edited = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class MessageEdit(Base):
    __tablename__ = "message_edits"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    message_id = Column(GUID(), ForeignKey("messages.id", ondelete="CASCADE"), nullable=False)
    old_content = Column(Text, nullable=False)
    edited_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class Campaign(Base):
    __tablename__ = "campaigns"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    instance_id = Column(GUID(), ForeignKey("instances.id", ondelete="CASCADE"), nullable=False)
    name = Column(Text, nullable=False)
    spreadsheet_url = Column(Text, default=None)
    bait_messages = Column(Text, default='')
    min_delay_seconds = Column(Integer, default=20, nullable=False)
    max_delay_seconds = Column(Integer, default=75, nullable=False)
    allowed_hours_start = Column(Text, default='08:00:00', nullable=False)
    allowed_hours_end = Column(Text, default='19:00:00', nullable=False)
    allowed_days = Column(Text, default='1,2,3,4,5', nullable=False)
    status = Column(Text, default='draft', nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class CampaignStep(Base):
    __tablename__ = "campaign_steps"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    campaign_id = Column(GUID(), ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=False)
    step_order = Column(Integer, nullable=False)
    message_text = Column(Text, nullable=False)
    media_url = Column(Text, default=None)
    media_type = Column(Text, default='text', nullable=False)
    file_name = Column(Text, default=None)
    mime_type = Column(Text, default=None)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (UniqueConstraint('campaign_id', 'step_order', name='uq_campaign_step'),)


class CampaignRecipient(Base):
    __tablename__ = "campaign_recipients"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    campaign_id = Column(GUID(), ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=False)
    phone_number = Column(Text, nullable=False)
    custom_variables = Column(Text, default='{}')
    status = Column(Text, default='pending', nullable=False)
    sent_at = Column(DateTime, default=None)
    delivered_at = Column(DateTime, default=None)
    read_at = Column(DateTime, default=None)
    replied_at = Column(DateTime, default=None)
    error_message = Column(Text, default=None)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class InstanceAuditLog(Base):
    __tablename__ = "instance_audit_logs"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    instance_id = Column(GUID(), ForeignKey("instances.id", ondelete="CASCADE"), nullable=False)
    event_type = Column(Text, nullable=False)
    ip_address = Column(Text, nullable=False)
    geo_city = Column(Text, default='Desconhecido', nullable=False)
    geo_region = Column(Text, default='Desconhecido', nullable=False)
    geo_country = Column(Text, default='Desconhecido', nullable=False)
    user_agent = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class OcrApiLog(Base):
    __tablename__ = "ocr_api_logs"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    instance_id = Column(GUID(), ForeignKey("instances.id", ondelete="CASCADE"), nullable=False)
    api_key_used = Column(Text, nullable=False)
    file_size_bytes = Column(Integer, nullable=False)
    file_extension = Column(Text, nullable=False)
    document_detected_type = Column(Text, default='unknown', nullable=False)
    processing_time_ms = Column(Integer, nullable=False)
    ip_address = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
