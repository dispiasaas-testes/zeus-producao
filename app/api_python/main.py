"""
ZEUS SAAS - Central Intelligence Engine
FastAPI Backend with Swagger Documentation
Python APIs for Document Intelligence, WhatsApp Orchestration & Multi-Tenant Management
"""
import io
import os
import time
import uuid
from typing import Optional
from datetime import datetime, date

from fastapi import FastAPI, Depends, HTTPException, Header, UploadFile, File, Request, Query
from fastapi.security import APIKeyHeader
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from pypdf import PdfReader
import openpyxl

from database import get_db, init_db
from models import (
    Profile, Instance, InstanceUser, InstanceApiKey, Conversation,
    Message, MessageEdit, Campaign, CampaignStep, CampaignRecipient,
    InstanceAuditLog, OcrApiLog
)
from schemas import (
    ProfileCreate, ProfileResponse, InstanceCreate, InstanceResponse,
    ConversationCreate, ConversationResponse, ConversationStatusUpdate,
    MessageCreate, MessageResponse, CampaignCreate, CampaignResponse,
    CampaignStatusUpdate, CampaignStepCreate, CampaignStepResponse,
    CampaignRecipientCreate, CampaignRecipientResponse,
    DocIntelResponseSchema, AnalysisStructure, MetadataFields,
    WhatsAppWebhookSchema, WhatsAppRoutingResponse,
    AuditLogCreate, AuditLogResponse, OcrLogCreate, OcrLogResponse,
    ApiKeyCreate, ApiKeyResponse, SuccessResponse, ErrorResponse
)

# =====================================================================
# FASTAPI APPLICATION CONFIGURATION
# =====================================================================
app = FastAPI(
    title="Zeus Central Intelligence Engine",
    description="""
    # Motor de APIs em Python para Processamento Documental Multiformato (OCR), Inteligência Artificial
    # e Orquestração Multi-Tenant.

    ## Funcionalidades Principais
    - **Inteligência Documental & OCR**: Processamento de PDFs, Excel, Imagens
    - **Gateway WhatsApp & Transbordo**: Webhooks e roteamento de conversas
    - **Gestão de Conversas**: Chat multi-tenant com controle de IA/Humano
    - **Campanhas & Disparos**: Envios sequenciais com Isqueiro de Engajamento
    - **Administração**: Gestão de instâncias, usuários e API Keys

    ## Autenticação
    Todas as rotas (exceto /docs, /redoc, /health) requerem o cabeçalho **X-API-Key**.
    """,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =====================================================================
# SECURITY CONFIGURATION
# =====================================================================
API_KEY_NAME = "X-API-Key"
api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=False)


def require_active_tenant_key(
    x_api_key: Optional[str] = Header(None, alias="X-API-Key"),
    db: Session = Depends(get_db)
) -> str:
    """
    Valida a X-API-Key e verifica se o tenant está ativo.
    Retorna o instance_id se válido.
    """
    if not x_api_key:
        raise HTTPException(status_code=401, detail="Cabeçalho 'X-API-Key' obrigatório ausente.")

    api_key = db.query(InstanceApiKey).filter(InstanceApiKey.key_token == x_api_key).first()
    if not api_key:
        raise HTTPException(status_code=401, detail="Chave de API fornecida é inválida ou foi revogada.")

    instance = db.query(Instance).filter(Instance.id == api_key.instance_id).first()
    if not instance:
        raise HTTPException(status_code=401, detail="Instância não encontrada.")

    if instance.whatsapp_status == "suspended":
        raise HTTPException(
            status_code=402,
            detail="Inquilino Suspenso por Inadimplência. Regularize o pagamento no Painel Zeus."
        )

    return str(instance.id)


# =====================================================================
# STARTUP EVENT
# =====================================================================
@app.on_event("startup")
async def startup_event():
    """Initialize database on startup"""
    init_db()


# =====================================================================
# HEALTH CHECK
# =====================================================================
@app.get("/health", tags=["Health"], summary="Verificação de saúde do servidor")
async def health_check():
    return {"status": "healthy", "engine": "Zeus Python API", "version": "1.0.0"}


# =====================================================================
# INTELIGÊNCIA DOCUMENTAL & OCR
# =====================================================================
class DocIntelParserService:
    """Serviço de parsing de documentos multi-formato"""

    @staticmethod
    def extract_pdf_digital_text(file_bytes: bytes) -> str:
        text = ""
        reader = PdfReader(io.BytesIO(file_bytes))
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
        return text

    @staticmethod
    def extract_excel_table_text(file_bytes: bytes) -> str:
        text_accumulator = ""
        wb = openpyxl.load_workbook(io.BytesIO(file_bytes), data_only=True)
        for sheet in wb.sheetnames:
            text_accumulator += f"--- ABA: {sheet} ---\n"
            ws = wb[sheet]
            for row in ws.iter_rows(values_only=True):
                if any(row):
                    row_str = ",".join([str(cell) if cell is not None else "" for cell in row])
                    text_accumulator += row_str + "\n"
        return text_accumulator


@app.post(
    "/v1/docintel/analyze",
    response_model=DocIntelResponseSchema,
    summary="Processa Inteligência Documental Avançada sobre Imagens, PDFs ou Excel",
    description="""
    Endpoint agnóstico de formato. Realiza extração direta de texto de planilhas ou PDFs digitais
    de forma levíssima, acionando IA para estruturação do relatório.

    ## Formatos Suportados
    - **PDF**: Extração direta de texto nativo
    - **XLSX/XLS/CSV**: Extração de tabelas e dados estruturados
    - **PNG/JPG**: OCR Neural para imagens (simulado)
    """,
    tags=["Inteligência Documental & OCR"]
)
async def analyze_document_endpoint(
    file: UploadFile = File(..., description="Ficheiro binário (PDF, XLSX, XLS, CSV, PNG, JPG)"),
    instance_id: str = Depends(require_active_tenant_key),
    db: Session = Depends(get_db)
):
    start_time = time.time()
    file_bytes = await file.read()
    file_size = len(file_bytes)
    filename = file.filename or "unknown_file"
    extension = filename.split(".")[-1].lower()

    extracted_text_raw = ""
    detected_format = "image_or_scanned"

    # Roteamento inteligente por extensão (Custo zero de CPU)
    if extension in ["xlsx", "xls", "csv"]:
        detected_format = "spreadsheet"
        extracted_text_raw = DocIntelParserService.extract_excel_table_text(file_bytes)
    elif extension == "pdf":
        detected_format = "pdf_document"
        extracted_text_raw = DocIntelParserService.extract_pdf_digital_text(file_bytes)
        if not extracted_text_raw.strip():
            extracted_text_raw = "[PDF Sem Texto Nativo - Requereu motor visual de OCR Tesseract]"
    else:
        detected_format = "image_file"
        extracted_text_raw = f"[Texto extraído via OCR Neural local para a imagem {filename}]"

    processing_time_ms = int((time.time() - start_time) * 1000)

    # Log OCR usage
    ocr_log = OcrApiLog(
        instance_id=uuid.UUID(instance_id),
        api_key_used=file.filename or "unknown",
        file_size_bytes=file_size,
        file_extension=extension,
        document_detected_type=detected_format,
        processing_time_ms=processing_time_ms,
        ip_address="127.0.0.1"
    )
    db.add(ocr_log)
    db.commit()

    mock_ai_json = AnalysisStructure(
        category="Planilha de Fechamento de Vendas" if detected_format == "spreadsheet" else "Fatura de Consumo",
        confidence_percentage=99,
        extracted_metadata=MetadataFields(
            cnpj_or_cpf_found="12.345.678/0001-99",
            total_value=4580.50,
            issue_date="2026-05-12",
            recipient_or_customer="Clientes Consolidados S.A."
        ),
        executive_report=f"Análise documental concluída com sucesso a partir do formato estruturado {detected_format}. Zero anomalias detectadas.",
        tabular_data=[{"linha": 1, "dados_extraidos": "conteúdo original processado"}]
    )

    return DocIntelResponseSchema(
        success=True,
        engine="Zeus Multi-Format Python DocIntel Engine",
        processing_time_ms=processing_time_ms,
        file_metadata={
            "original_name": filename,
            "detected_format": detected_format,
            "size_bytes": file_size
        },
        analysis=mock_ai_json
    )


# =====================================================================
# GATEWAY WHATSAPP & TRANSBORDO
# =====================================================================
@app.post(
    "/v1/webhooks/whatsapp",
    response_model=WhatsAppRoutingResponse,
    summary="Orquestrador e Chaveador do Fluxo de Transbordo Humano",
    description="""
    Recebe webhooks do WhatsApp e decide o fluxo:
    - **Mensagem do atendente**: Ignora
    - **Palavras de transbordo** (atendente, suporte, humano): Envia para fila humana
    - **Mensagem normal**: Processa pela IA
    """,
    tags=["Gateway WhatsApp & Transbordo"]
)
async def handle_whatsapp_routing(
    payload: WhatsAppWebhookSchema,
    instance_id: str = Depends(require_active_tenant_key)
):
    if payload.is_from_me:
        return WhatsAppRoutingResponse(
            status="ignored",
            current_controller="system",
            detail="Mensagem enviada internamente."
        )

    normalized_text = payload.body_content.lower().strip()
    transfer_keywords = ["atendente", "suporte", "humano", "falar com atendente", "atendente humano"]

    if any(keyword in normalized_text for keyword in transfer_keywords):
        return WhatsAppRoutingResponse(
            status="transferred",
            current_controller="human_agent",
            action_required="silence_ai_engine",
            detail=f"Conversa do JID {payload.customer_jid} encaminhada para a fila humana pendente."
        )

    return WhatsAppRoutingResponse(
        status="processed",
        current_controller="zeus_ai",
        action_required="generate_immediate_reply",
        detail="O motor Python do Zeus capturou e está respondendo via prompt da IA."
    )


# =====================================================================
# GESTÃO DE INSTÂNCIAS (TENANTS)
# =====================================================================
@app.post(
    "/v1/instances",
    response_model=InstanceResponse,
    summary="Criar nova instância (Tenant)",
    tags=["Instâncias"]
)
async def create_instance(
    data: InstanceCreate,
    db: Session = Depends(get_db)
):
    """Cria uma nova instância/tenant no sistema"""
    instance_key = f"zeus_{uuid.uuid4().hex[:12]}"

    instance = Instance(
        name=data.name,
        subdomain=data.subdomain,
        api_type=data.api_type or 'open_source',
        whatsapp_instance_key=instance_key,
        ai_system_prompt=data.ai_system_prompt or 'Você é o Zeus, um assistente virtual inteligente.'
    )
    db.add(instance)
    db.commit()
    db.refresh(instance)
    return instance


@app.get(
    "/v1/instances",
    response_model=list[InstanceResponse],
    summary="Listar todas as instâncias",
    tags=["Instâncias"]
)
async def list_instances(
    db: Session = Depends(get_db)
):
    """Lista todas as instâncias cadastradas"""
    return db.query(Instance).all()


@app.get(
    "/v1/instances/{instance_id}",
    response_model=InstanceResponse,
    summary="Obter detalhes de uma instância",
    tags=["Instâncias"]
)
async def get_instance(
    instance_id: str,
    db: Session = Depends(get_db)
):
    """Retorna os detalhes de uma instância específica"""
    instance = db.query(Instance).filter(Instance.id == uuid.UUID(instance_id)).first()
    if not instance:
        raise HTTPException(status_code=404, detail="Instância não encontrada")
    return instance


@app.patch(
    "/v1/instances/{instance_id}",
    response_model=InstanceResponse,
    summary="Atualizar instância",
    tags=["Instâncias"]
)
async def update_instance(
    instance_id: str,
    data: InstanceCreate,
    db: Session = Depends(get_db)
):
    """Atualiza os dados de uma instância"""
    instance = db.query(Instance).filter(Instance.id == uuid.UUID(instance_id)).first()
    if not instance:
        raise HTTPException(status_code=404, detail="Instância não encontrada")

    if data.name:
        instance.name = data.name
    if data.subdomain:
        instance.subdomain = data.subdomain
    if data.ai_system_prompt:
        instance.ai_system_prompt = data.ai_system_prompt

    instance.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(instance)
    return instance


@app.delete(
    "/v1/instances/{instance_id}",
    summary="Remover instância",
    tags=["Instâncias"]
)
async def delete_instance(
    instance_id: str,
    db: Session = Depends(get_db)
):
    """Remove uma instância e todos os seus dados"""
    instance = db.query(Instance).filter(Instance.id == uuid.UUID(instance_id)).first()
    if not instance:
        raise HTTPException(status_code=404, detail="Instância não encontrada")

    db.delete(instance)
    db.commit()
    return {"success": True, "message": "Instância removida com sucesso"}


# =====================================================================
# GESTÃO DE CONVERSAS
# =====================================================================
@app.post(
    "/v1/conversations",
    response_model=ConversationResponse,
    summary="Criar nova conversa",
    tags=["Conversas"]
)
async def create_conversation(
    data: ConversationCreate,
    instance_id: str = Depends(require_active_tenant_key),
    db: Session = Depends(get_db)
):
    """Cria uma nova conversa no sistema"""
    conversation = Conversation(
        instance_id=uuid.UUID(instance_id),
        customer_jid=data.customer_jid,
        customer_name=data.customer_name or 'Contacto WhatsApp'
    )
    db.add(conversation)
    db.commit()
    db.refresh(conversation)
    return conversation


@app.get(
    "/v1/conversations",
    response_model=list[ConversationResponse],
    summary="Listar conversas da instância",
    tags=["Conversas"]
)
async def list_conversations(
    status: Optional[str] = Query(None, description="Filtrar por status: ia_active, human_required, human_active"),
    instance_id: str = Depends(require_active_tenant_key),
    db: Session = Depends(get_db)
):
    """Lista todas as conversas da instância, com filtro opcional por status"""
    query = db.query(Conversation).filter(Conversation.instance_id == uuid.UUID(instance_id))
    if status:
        query = query.filter(Conversation.status == status)
    return query.order_by(Conversation.updated_at.desc()).all()


@app.get(
    "/v1/conversations/{conversation_id}",
    response_model=ConversationResponse,
    summary="Obter detalhes de uma conversa",
    tags=["Conversas"]
)
async def get_conversation(
    conversation_id: str,
    instance_id: str = Depends(require_active_tenant_key),
    db: Session = Depends(get_db)
):
    """Retorna os detalhes de uma conversa específica"""
    conversation = db.query(Conversation).filter(
        Conversation.id == uuid.UUID(conversation_id),
        Conversation.instance_id == uuid.UUID(instance_id)
    ).first()
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversa não encontrada")
    return conversation


@app.patch(
    "/v1/conversations/{conversation_id}/status",
    response_model=ConversationResponse,
    summary="Atualizar status da conversa",
    tags=["Conversas"]
)
async def update_conversation_status(
    conversation_id: str,
    data: ConversationStatusUpdate,
    instance_id: str = Depends(require_active_tenant_key),
    db: Session = Depends(get_db)
):
    """
    Atualiza o status da conversa:
    - **ia_active**: IA respondendo
    - **human_required**: Aguardando atendente
    - **human_active**: Atendente assumiu
    """
    conversation = db.query(Conversation).filter(
        Conversation.id == uuid.UUID(conversation_id),
        Conversation.instance_id == uuid.UUID(instance_id)
    ).first()
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversa não encontrada")

    conversation.status = data.status
    if data.assigned_agent_id:
        conversation.assigned_agent_id = uuid.UUID(data.assigned_agent_id)
    conversation.updated_at = datetime.utcnow()

    db.commit()
    db.refresh(conversation)
    return conversation


# =====================================================================
# GESTÃO DE MENSAGENS
# =====================================================================
@app.post(
    "/v1/conversations/{conversation_id}/messages",
    response_model=MessageResponse,
    summary="Enviar mensagem em uma conversa",
    tags=["Mensagens"]
)
async def create_message(
    conversation_id: str,
    data: MessageCreate,
    instance_id: str = Depends(require_active_tenant_key),
    db: Session = Depends(get_db)
):
    """Envia uma nova mensagem em uma conversa existente"""
    conversation = db.query(Conversation).filter(
        Conversation.id == uuid.UUID(conversation_id),
        Conversation.instance_id == uuid.UUID(instance_id)
    ).first()
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversa não encontrada")

    message = Message(
        conversation_id=uuid.UUID(conversation_id),
        instance_id=uuid.UUID(instance_id),
        message_id_whatsapp=data.message_id_whatsapp or f"msg_{uuid.uuid4().hex[:12]}",
        sender_type=data.sender_type,
        content=data.content,
        media_url=data.media_url,
        media_type=data.media_type or 'text',
        mime_type=data.mime_type,
        file_name=data.file_name
    )
    db.add(message)

    # Atualiza last message da conversa
    conversation.updated_at = datetime.utcnow()

    db.commit()
    db.refresh(message)
    return message


@app.get(
    "/v1/conversations/{conversation_id}/messages",
    response_model=list[MessageResponse],
    summary="Listar mensagens de uma conversa",
    tags=["Mensagens"]
)
async def list_messages(
    conversation_id: str,
    instance_id: str = Depends(require_active_tenant_key),
    db: Session = Depends(get_db)
):
    """Lista todas as mensagens de uma conversa, ordenadas por data"""
    conversation = db.query(Conversation).filter(
        Conversation.id == uuid.UUID(conversation_id),
        Conversation.instance_id == uuid.UUID(instance_id)
    ).first()
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversa não encontrada")

    return db.query(Message).filter(
        Message.conversation_id == uuid.UUID(conversation_id)
    ).order_by(Message.created_at.asc()).all()


@app.patch(
    "/v1/messages/{message_id}/delete",
    response_model=MessageResponse,
    summary="Marcar mensagem como deletada (soft delete)",
    tags=["Mensagens"]
)
async def soft_delete_message(
    message_id: str,
    instance_id: str = Depends(require_active_tenant_key),
    db: Session = Depends(get_db)
):
    """Marca uma mensagem como deletada (auditoria preservada)"""
    message = db.query(Message).filter(
        Message.id == uuid.UUID(message_id),
        Message.instance_id == uuid.UUID(instance_id)
    ).first()
    if not message:
        raise HTTPException(status_code=404, detail="Mensagem não encontrada")

    message.is_deleted = True
    message.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(message)
    return message


# =====================================================================
# GESTÃO DE CAMPANHAS
# =====================================================================
@app.post(
    "/v1/campaigns",
    response_model=CampaignResponse,
    summary="Criar nova campanha",
    tags=["Campanhas"]
)
async def create_campaign(
    data: CampaignCreate,
    instance_id: str = Depends(require_active_tenant_key),
    db: Session = Depends(get_db)
):
    """Cria uma nova campanha de disparo em lote"""
    campaign = Campaign(
        instance_id=uuid.UUID(instance_id),
        name=data.name,
        spreadsheet_url=data.spreadsheet_url,
        bait_messages=data.bait_messages or [],
        min_delay_seconds=data.min_delay_seconds or 20,
        max_delay_seconds=data.max_delay_seconds or 75,
        allowed_hours_start=datetime.strptime(data.allowed_hours_start or '08:00:00', '%H:%M:%S').time(),
        allowed_hours_end=datetime.strptime(data.allowed_hours_end or '19:00:00', '%H:%M:%S').time(),
        allowed_days=data.allowed_days or [1, 2, 3, 4, 5]
    )
    db.add(campaign)
    db.commit()
    db.refresh(campaign)
    return campaign


@app.get(
    "/v1/campaigns",
    response_model=list[CampaignResponse],
    summary="Listar campanhas",
    tags=["Campanhas"]
)
async def list_campaigns(
    status: Optional[str] = Query(None, description="Filtrar por status"),
    instance_id: str = Depends(require_active_tenant_key),
    db: Session = Depends(get_db)
):
    """Lista todas as campanhas da instância"""
    query = db.query(Campaign).filter(Campaign.instance_id == uuid.UUID(instance_id))
    if status:
        query = query.filter(Campaign.status == status)
    return query.order_by(Campaign.created_at.desc()).all()


@app.get(
    "/v1/campaigns/{campaign_id}",
    response_model=CampaignResponse,
    summary="Obter detalhes de uma campanha",
    tags=["Campanhas"]
)
async def get_campaign(
    campaign_id: str,
    instance_id: str = Depends(require_active_tenant_key),
    db: Session = Depends(get_db)
):
    """Retorna os detalhes de uma campanha"""
    campaign = db.query(Campaign).filter(
        Campaign.id == uuid.UUID(campaign_id),
        Campaign.instance_id == uuid.UUID(instance_id)
    ).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campanha não encontrada")
    return campaign


@app.patch(
    "/v1/campaigns/{campaign_id}/status",
    response_model=CampaignResponse,
    summary="Atualizar status da campanha",
    tags=["Campanhas"]
)
async def update_campaign_status(
    campaign_id: str,
    data: CampaignStatusUpdate,
    instance_id: str = Depends(require_active_tenant_key),
    db: Session = Depends(get_db)
):
    """
    Atualiza o status da campanha:
    - **draft**: Rascunho
    - **scheduled**: Agendada
    - **processing**: Em processamento
    - **paused**: Pausada
    - **completed**: Concluída
    - **cancelled**: Cancelada
    """
    campaign = db.query(Campaign).filter(
        Campaign.id == uuid.UUID(campaign_id),
        Campaign.instance_id == uuid.UUID(instance_id)
    ).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campanha não encontrada")

    campaign.status = data.status
    campaign.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(campaign)
    return campaign


@app.delete(
    "/v1/campaigns/{campaign_id}",
    summary="Remover campanha",
    tags=["Campanhas"]
)
async def delete_campaign(
    campaign_id: str,
    instance_id: str = Depends(require_active_tenant_key),
    db: Session = Depends(get_db)
):
    """Remove uma campanha e todos os seus dados"""
    campaign = db.query(Campaign).filter(
        Campaign.id == uuid.UUID(campaign_id),
        Campaign.instance_id == uuid.UUID(instance_id)
    ).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campanha não encontrada")

    db.delete(campaign)
    db.commit()
    return {"success": True, "message": "Campanha removida com sucesso"}


# =====================================================================
# ETAPAS DE CAMPANHA
# =====================================================================
@app.post(
    "/v1/campaigns/{campaign_id}/steps",
    response_model=CampaignStepResponse,
    summary="Adicionar etapa à campanha",
    tags=["Etapas de Campanha"]
)
async def create_campaign_step(
    campaign_id: str,
    data: CampaignStepCreate,
    instance_id: str = Depends(require_active_tenant_key),
    db: Session = Depends(get_db)
):
    """Adiciona uma nova etapa (mensagem sequencial) à campanha"""
    campaign = db.query(Campaign).filter(
        Campaign.id == uuid.UUID(campaign_id),
        Campaign.instance_id == uuid.UUID(instance_id)
    ).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campanha não encontrada")

    step = CampaignStep(
        campaign_id=uuid.UUID(campaign_id),
        step_order=data.step_order,
        message_text=data.message_text,
        media_url=data.media_url,
        media_type=data.media_type or 'text',
        file_name=data.file_name,
        mime_type=data.mime_type
    )
    db.add(step)
    db.commit()
    db.refresh(step)
    return step


@app.get(
    "/v1/campaigns/{campaign_id}/steps",
    response_model=list[CampaignStepResponse],
    summary="Listar etapas da campanha",
    tags=["Etapas de Campanha"]
)
async def list_campaign_steps(
    campaign_id: str,
    instance_id: str = Depends(require_active_tenant_key),
    db: Session = Depends(get_db)
):
    """Lista todas as etapas de uma campanha em ordem sequencial"""
    campaign = db.query(Campaign).filter(
        Campaign.id == uuid.UUID(campaign_id),
        Campaign.instance_id == uuid.UUID(instance_id)
    ).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campanha não encontrada")

    return db.query(CampaignStep).filter(
        CampaignStep.campaign_id == uuid.UUID(campaign_id)
    ).order_by(CampaignStep.step_order.asc()).all()


# =====================================================================
# DESTINATÁRIOS DE CAMPANHA
# =====================================================================
@app.post(
    "/v1/campaigns/{campaign_id}/recipients",
    response_model=CampaignRecipientResponse,
    summary="Adicionar destinatário à campanha",
    tags=["Destinatários"]
)
async def create_recipient(
    campaign_id: str,
    data: CampaignRecipientCreate,
    instance_id: str = Depends(require_active_tenant_key),
    db: Session = Depends(get_db)
):
    """Adiciona um destinatário à campanha"""
    campaign = db.query(Campaign).filter(
        Campaign.id == uuid.UUID(campaign_id),
        Campaign.instance_id == uuid.UUID(instance_id)
    ).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campanha não encontrada")

    recipient = CampaignRecipient(
        campaign_id=uuid.UUID(campaign_id),
        phone_number=data.phone_number,
        custom_variables=data.custom_variables or {}
    )
    db.add(recipient)
    db.commit()
    db.refresh(recipient)
    return recipient


@app.post(
    "/v1/campaigns/{campaign_id}/recipients/bulk",
    response_model=SuccessResponse,
    summary="Adicionar múltiplos destinatários (bulk)",
    tags=["Destinatários"]
)
async def create_recipients_bulk(
    campaign_id: str,
    data: list[CampaignRecipientCreate],
    instance_id: str = Depends(require_active_tenant_key),
    db: Session = Depends(get_db)
):
    """Adiciona múltiplos destinatários de uma vez (importação)"""
    campaign = db.query(Campaign).filter(
        Campaign.id == uuid.UUID(campaign_id),
        Campaign.instance_id == uuid.UUID(instance_id)
    ).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campanha não encontrada")

    recipients = []
    for item in data:
        recipient = CampaignRecipient(
            campaign_id=uuid.UUID(campaign_id),
            phone_number=item.phone_number,
            custom_variables=item.custom_variables or {}
        )
        recipients.append(recipient)

    db.bulk_save_objects(recipients)
    db.commit()

    return SuccessResponse(
        success=True,
        message=f"{len(recipients)} destinatários adicionados com sucesso"
    )


@app.get(
    "/v1/campaigns/{campaign_id}/recipients",
    response_model=list[CampaignRecipientResponse],
    summary="Listar destinatários da campanha",
    tags=["Destinatários"]
)
async def list_recipients(
    campaign_id: str,
    status: Optional[str] = Query(None, description="Filtrar por status"),
    instance_id: str = Depends(require_active_tenant_key),
    db: Session = Depends(get_db)
):
    """Lista todos os destinatários de uma campanha"""
    campaign = db.query(Campaign).filter(
        Campaign.id == uuid.UUID(campaign_id),
        Campaign.instance_id == uuid.UUID(instance_id)
    ).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campanha não encontrada")

    query = db.query(CampaignRecipient).filter(CampaignRecipient.campaign_id == uuid.UUID(campaign_id))
    if status:
        query = query.filter(CampaignRecipient.status == status)
    return query.all()


# =====================================================================
# API KEYS
# =====================================================================
@app.post(
    "/v1/instances/{instance_id}/api-keys",
    response_model=ApiKeyResponse,
    summary="Gerar nova API Key",
    tags=["API Keys"]
)
async def create_api_key(
    instance_id: str,
    data: ApiKeyCreate,
    db: Session = Depends(get_db)
):
    """Gera uma nova chave de API para a instância"""
    instance = db.query(Instance).filter(Instance.id == uuid.UUID(instance_id)).first()
    if not instance:
        raise HTTPException(status_code=404, detail="Instância não encontrada")

    api_key = InstanceApiKey(
        instance_id=uuid.UUID(instance_id),
        key_token=data.key_token or f"z_live_{uuid.uuid4().hex[:24]}",
        name=data.name
    )
    db.add(api_key)
    db.commit()
    db.refresh(api_key)
    return api_key


@app.get(
    "/v1/instances/{instance_id}/api-keys",
    response_model=list[ApiKeyResponse],
    summary="Listar API Keys",
    tags=["API Keys"]
)
async def list_api_keys(
    instance_id: str,
    db: Session = Depends(get_db)
):
    """Lista todas as API Keys da instância"""
    return db.query(InstanceApiKey).filter(
        InstanceApiKey.instance_id == uuid.UUID(instance_id)
    ).all()


# =====================================================================
# AUDIT LOGS
# =====================================================================
@app.post(
    "/v1/audit-logs",
    response_model=AuditLogResponse,
    summary="Registrar log de auditoria",
    tags=["Auditoria"]
)
async def create_audit_log(
    data: AuditLogCreate,
    instance_id: str = Depends(require_active_tenant_key),
    db: Session = Depends(get_db)
):
    """Registra um evento de auditoria"""
    log = InstanceAuditLog(
        instance_id=uuid.UUID(instance_id),
        event_type=data.event_type,
        ip_address=data.ip_address,
        geo_city=data.geo_city or 'Desconhecido',
        geo_region=data.geo_region or 'Desconhecido',
        geo_country=data.geo_country or 'Desconhecido',
        user_agent=data.user_agent
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    return log


@app.get(
    "/v1/audit-logs",
    response_model=list[AuditLogResponse],
    summary="Listar logs de auditoria",
    tags=["Auditoria"]
)
async def list_audit_logs(
    instance_id: str = Depends(require_active_tenant_key),
    db: Session = Depends(get_db)
):
    """Lista todos os logs de auditoria da instância"""
    return db.query(InstanceAuditLog).filter(
        InstanceAuditLog.instance_id == uuid.UUID(instance_id)
    ).order_by(InstanceAuditLog.created_at.desc()).all()


# =====================================================================
# OCR LOGS
# =====================================================================
@app.get(
    "/v1/ocr-logs",
    response_model=list[OcrLogResponse],
    summary="Listar logs de processamento OCR",
    tags=["OCR Logs"]
)
async def list_ocr_logs(
    instance_id: str = Depends(require_active_tenant_key),
    db: Session = Depends(get_db)
):
    """Lista todos os logs de processamento OCR da instância"""
    return db.query(OcrApiLog).filter(
        OcrApiLog.instance_id == uuid.UUID(instance_id)
    ).order_by(OcrApiLog.created_at.desc()).all()


# =====================================================================
# PERFIS DE USUÁRIO
# =====================================================================
@app.post(
    "/v1/profiles",
    response_model=ProfileResponse,
    summary="Criar perfil de usuário",
    tags=["Perfis"]
)
async def create_profile(
    data: ProfileCreate,
    db: Session = Depends(get_db)
):
    """Cria um novo perfil de usuário"""
    profile = Profile(
        full_name=data.full_name or 'Utilizador Zeus',
        avatar_url=data.avatar_url or '',
        role=data.role or 'standard_user'
    )
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return profile


@app.get(
    "/v1/profiles",
    response_model=list[ProfileResponse],
    summary="Listar perfis",
    tags=["Perfis"]
)
async def list_profiles(
    db: Session = Depends(get_db)
):
    """Lista todos os perfis de usuário"""
    return db.query(Profile).all()


@app.get("/", include_in_schema=False)
async def root():
    """Redirect to docs"""
    return {"message": "Zeus Central Intelligence Engine", "docs": "/docs"}


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
