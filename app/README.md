# ZEUS SAAS - Central Intelligence Engine

Sistema completo de atendimento via WhatsApp com IA, campanhas de disparo em massa com proteção anti-ban, e processamento documental (OCR).

## Arquitetura

- **Frontend**: React 19 + TypeScript + Tailwind CSS + shadcn/ui
- **Backend**: Python FastAPI + SQLAlchemy + SQLite (PostgreSQL-ready)
- **Cache Local**: IndexedDB para acesso offline às conversas

## Estrutura do Projeto

```
app/
├── dist/                 # Frontend buildado (deploy)
├── src/                  # Frontend React
│   ├── sections/         # Componentes principais
│   │   └── ZeusConsole.tsx
│   ├── hooks/            # Hooks customizados
│   │   ├── useIndexedDB.ts
│   │   └── useZeusAPI.ts
│   ├── types/            # Tipos TypeScript
│   │   └── zeus.ts
│   └── App.tsx
├── api_python/           # Backend FastAPI
│   ├── main.py           # APIs principais
│   ├── models.py         # SQLAlchemy models
│   ├── schemas.py        # Pydantic schemas
│   ├── database.py       # Config DB
│   ├── seed.py           # Dados demo
│   ├── start_server.py   # Script de inicialização
│   └── requirements.txt  # Dependências Python
```

## Como Executar

### 1. Backend Python (FastAPI + Swagger)

```bash
cd api_python

# Instalar dependências
pip3 install -r requirements.txt

# Iniciar servidor
python3 start_server.py
```

O servidor iniciará em:
- API: http://localhost:8000
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### 2. Frontend React

```bash
# Na raiz do projeto
npm run build

# Para desenvolvimento
npm run dev
```

## APIs Disponíveis (FastAPI + Swagger)

### Autenticação
Todas as rotas requerem header `X-API-Key`.

Chave demo: `z_live_demo_telecom_key_12345`

### Endpoints

| Método | Endpoint | Descrição |
|--------|----------|-----------|
| POST | `/v1/docintel/analyze` | Análise OCR de PDFs/Excel/Imagens |
| POST | `/v1/webhooks/whatsapp` | Webhook para roteamento WhatsApp |
| GET | `/v1/instances` | Listar instâncias (tenants) |
| POST | `/v1/instances` | Criar instância |
| GET | `/v1/instances/{id}` | Obter instância |
| PATCH | `/v1/instances/{id}` | Atualizar instância |
| DELETE | `/v1/instances/{id}` | Remover instância |
| GET | `/v1/conversations` | Listar conversas |
| POST | `/v1/conversations` | Criar conversa |
| PATCH | `/v1/conversations/{id}/status` | Atualizar status |
| GET | `/v1/conversations/{id}/messages` | Listar mensagens |
| POST | `/v1/conversations/{id}/messages` | Enviar mensagem |
| GET | `/v1/campaigns` | Listar campanhas |
| POST | `/v1/campaigns` | Criar campanha |
| PATCH | `/v1/campaigns/{id}/status` | Atualizar status |
| DELETE | `/v1/campaigns/{id}` | Remover campanha |
| GET | `/v1/audit-logs` | Logs de auditoria |
| GET | `/v1/ocr-logs` | Logs de OCR |
| GET | `/health` | Health check |

## Funcionalidades

### 1. Central de Atendimento (Chat)
- Clone do WhatsApp Business
- Cache local via IndexedDB
- Controle de transbordo IA → Humano
- Status: IA Operando / Transbordo / Chat Seu
- Filtro de conversas por status

### 2. Campanhas de Disparo
- Criação de campanhas com múltiplas etapas
- Isqueiro de Engajamento (Anti-Ban)
- Frases de isca configuráveis
- Delay randômico entre mensagens
- Controle de status (rascunho, agendada, processando, pausada, concluída)

### 3. Inteligência Documental (OCR)
- Upload de PDFs, Excel, CSV, Imagens
- Extração de texto e metadados
- Categorização automática
- Relatório executivo estruturado

### 4. Widget de Risco de Banimento
- Score de risco em tempo real
- Diagnóstico heurístico
- Recomendações de segurança

## Modelo de Dados

O sistema segue o blueprint com as seguintes entidades:
- **profiles**: Usuários globais
- **instances**: Tenants/Empresas
- **instance_users**: Vínculo usuário-instância
- **conversations**: Conversas WhatsApp
- **messages**: Mensagens com suporte multimídia
- **campaigns**: Campanhas de disparo
- **campaign_steps**: Etapas sequenciais
- **campaign_recipients**: Destinatários
- **instance_audit_logs**: Logs de auditoria
- **ocr_api_logs**: Logs de processamento OCR

## Segurança

- Autenticação via X-API-Key
- Isolamento multi-tenant
- Soft delete de mensagens
- Auditoria de edições
- Validação de status financeiro (402 para inadimplentes)
