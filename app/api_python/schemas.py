"""
ZEUS SAAS - Pydantic Schemas
Request/Response models with Swagger documentation
"""
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime, time
from uuid import UUID


# =====================================================================
# AUTH SCHEMAS
# =====================================================================
class TokenPayload(BaseModel):
    sub: Optional[str] = None
    exp: Optional[int] = None


class LoginRequest(BaseModel):
    email: str
    password: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: Dict[str, Any]


# =====================================================================
# PROFILE SCHEMAS
# =====================================================================
class ProfileCreate(BaseModel):
    full_name: Optional[str] = None
    avatar_url: Optional[str] = None
    role: Optional[str] = 'standard_user'


class ProfileResponse(BaseModel):
    id: UUID
    full_name: Optional[str]
    avatar_url: Optional[str]
    role: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# =====================================================================
# INSTANCE SCHEMAS
# =====================================================================
class InstanceCreate(BaseModel):
    name: str
    subdomain: Optional[str] = None
    api_type: Optional[str] = 'open_source'
    ai_system_prompt: Optional[str] = 'Você é o Zeus, um assistente virtual inteligente.'


class InstanceResponse(BaseModel):
    id: UUID
    name: str
    subdomain: Optional[str]
    api_type: str
    whatsapp_status: str
    whatsapp_instance_key: str
    ai_system_prompt: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# =====================================================================
# CONVERSATION SCHEMAS
# =====================================================================
class ConversationCreate(BaseModel):
    customer_jid: str
    customer_name: Optional[str] = 'Contacto WhatsApp'


class ConversationResponse(BaseModel):
    id: UUID
    instance_id: UUID
    customer_jid: str
    customer_name: str
    status: str
    assigned_agent_id: Optional[UUID]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ConversationStatusUpdate(BaseModel):
    status: str = Field(..., description="ia_active | human_required | human_active")
    assigned_agent_id: Optional[str] = None


# =====================================================================
# MESSAGE SCHEMAS
# =====================================================================
class MessageCreate(BaseModel):
    content: str
    sender_type: str = Field(..., description="customer | ia | agent")
    message_id_whatsapp: Optional[str] = ""
    media_url: Optional[str] = None
    media_type: Optional[str] = 'text'
    mime_type: Optional[str] = None
    file_name: Optional[str] = None


class MessageResponse(BaseModel):
    id: UUID
    conversation_id: UUID
    instance_id: UUID
    message_id_whatsapp: str
    sender_type: str
    agent_id: Optional[UUID]
    content: str
    media_url: Optional[str]
    media_type: str
    mime_type: Optional[str]
    file_name: Optional[str]
    is_deleted: bool
    was_edited: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# =====================================================================
# CAMPAIGN SCHEMAS
# =====================================================================
class CampaignCreate(BaseModel):
    name: str
    spreadsheet_url: Optional[str] = None
    bait_messages: Optional[List[str]] = []
    min_delay_seconds: Optional[int] = 20
    max_delay_seconds: Optional[int] = 75
    allowed_hours_start: Optional[str] = '08:00:00'
    allowed_hours_end: Optional[str] = '19:00:00'
    allowed_days: Optional[List[int]] = [1, 2, 3, 4, 5]


class CampaignResponse(BaseModel):
    id: UUID
    instance_id: UUID
    name: str
    spreadsheet_url: Optional[str]
    bait_messages: List[str]
    min_delay_seconds: int
    max_delay_seconds: int
    allowed_hours_start: str
    allowed_hours_end: str
    allowed_days: List[int]
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class CampaignStatusUpdate(BaseModel):
    status: str = Field(..., description="draft | scheduled | processing | paused | completed | cancelled")


# =====================================================================
# CAMPAIGN STEP SCHEMAS
# =====================================================================
class CampaignStepCreate(BaseModel):
    step_order: int
    message_text: str
    media_url: Optional[str] = None
    media_type: Optional[str] = 'text'
    file_name: Optional[str] = None
    mime_type: Optional[str] = None


class CampaignStepResponse(BaseModel):
    id: UUID
    campaign_id: UUID
    step_order: int
    message_text: str
    media_url: Optional[str]
    media_type: str
    file_name: Optional[str]
    mime_type: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


# =====================================================================
# CAMPAIGN RECIPIENT SCHEMAS
# =====================================================================
class CampaignRecipientCreate(BaseModel):
    phone_number: str
    custom_variables: Optional[Dict[str, Any]] = {}


class CampaignRecipientResponse(BaseModel):
    id: UUID
    campaign_id: UUID
    phone_number: str
    custom_variables: Dict[str, Any]
    status: str
    sent_at: Optional[datetime]
    delivered_at: Optional[datetime]
    read_at: Optional[datetime]
    replied_at: Optional[datetime]
    error_message: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


# =====================================================================
# DOCUMENT INTELLIGENCE (OCR) SCHEMAS
# =====================================================================
class MetadataFields(BaseModel):
    cnpj_or_cpf_found: Optional[str] = Field(None, description="Documento federal localizado no texto.")
    total_value: Optional[float] = Field(None, description="Valor financeiro consolidado do documento.")
    issue_date: Optional[str] = Field(None, description="Data de emissão mapeada.")
    recipient_or_customer: Optional[str] = Field(None, description="Nome da entidade destinatária.")


class AnalysisStructure(BaseModel):
    category: str = Field(..., description="Categoria identificada pela IA (ex: Nota Fiscal, Fatura, Contrato).")
    confidence_percentage: int = Field(..., description="Acurácia estimada do processamento.")
    extracted_metadata: MetadataFields
    executive_report: str = Field(..., description="Relatório descritivo estruturado da análise.")
    tabular_data: List[dict] = Field(default=[], description="Matriz de linhas e colunas extraídas de tabelas nativas.")


class DocIntelResponseSchema(BaseModel):
    success: bool
    engine: str
    processing_time_ms: int
    file_metadata: dict
    analysis: AnalysisStructure


# =====================================================================
# WHATSAPP WEBHOOK SCHEMAS
# =====================================================================
class WhatsAppWebhookSchema(BaseModel):
    instance_key: str
    customer_jid: str
    customer_name: str
    body_content: str
    is_from_me: bool


class WhatsAppRoutingResponse(BaseModel):
    status: str
    current_controller: str
    action_required: Optional[str] = None
    detail: str


# =====================================================================
# API KEY SCHEMAS
# =====================================================================
class ApiKeyCreate(BaseModel):
    name: str
    key_token: str


class ApiKeyResponse(BaseModel):
    id: UUID
    instance_id: UUID
    key_token: str
    name: str
    created_at: datetime

    class Config:
        from_attributes = True


# =====================================================================
# AUDIT LOG SCHEMAS
# =====================================================================
class AuditLogCreate(BaseModel):
    event_type: str
    ip_address: str
    geo_city: Optional[str] = 'Desconhecido'
    geo_region: Optional[str] = 'Desconhecido'
    geo_country: Optional[str] = 'Desconhecido'
    user_agent: Optional[str] = None


class AuditLogResponse(BaseModel):
    id: UUID
    instance_id: UUID
    event_type: str
    ip_address: str
    geo_city: str
    geo_region: str
    geo_country: str
    user_agent: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


# =====================================================================
# OCR LOG SCHEMAS
# =====================================================================
class OcrLogCreate(BaseModel):
    api_key_used: str
    file_size_bytes: int
    file_extension: str
    document_detected_type: Optional[str] = 'unknown'
    processing_time_ms: int
    ip_address: str


class OcrLogResponse(BaseModel):
    id: UUID
    instance_id: UUID
    api_key_used: str
    file_size_bytes: int
    file_extension: str
    document_detected_type: str
    processing_time_ms: int
    ip_address: str
    created_at: datetime

    class Config:
        from_attributes = True


# =====================================================================
# GENERIC RESPONSES
# =====================================================================
class SuccessResponse(BaseModel):
    success: bool
    message: str
    data: Optional[Any] = None


class ErrorResponse(BaseModel):
    detail: str
    status_code: int = 400
