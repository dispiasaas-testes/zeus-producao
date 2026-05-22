/**
 * ZEUS SAAS - Type Definitions
 */

export type ConversationStatus = 'ia_active' | 'human_required' | 'human_active';
export type UserRole = 'instance_admin' | 'agent';
export type CampaignStatus = 'draft' | 'scheduled' | 'processing' | 'paused' | 'completed' | 'cancelled';
export type MediaType = 'text' | 'image' | 'video' | 'audio' | 'document';

export interface Profile {
  id: string;
  full_name: string;
  avatar_url: string;
  role: string;
  created_at: string;
  updated_at: string;
}

export interface Instance {
  id: string;
  name: string;
  subdomain: string;
  api_type: string;
  whatsapp_status: string;
  whatsapp_instance_key: string;
  ai_system_prompt: string;
  created_at: string;
  updated_at: string;
}

export interface Conversation {
  id: string;
  instance_id: string;
  customer_jid: string;
  customer_name: string;
  status: ConversationStatus;
  assigned_agent_id: string | null;
  created_at: string;
  updated_at: string;
  messages?: Message[];
}

export interface Message {
  id: string;
  conversation_id: string;
  instance_id: string;
  message_id_whatsapp: string;
  sender_type: 'customer' | 'ia' | 'agent';
  agent_id: string | null;
  content: string;
  media_url: string | null;
  media_type: MediaType;
  mime_type: string | null;
  file_name: string | null;
  is_deleted: boolean;
  was_edited: boolean;
  created_at: string;
  updated_at: string;
}

export interface Campaign {
  id: string;
  instance_id: string;
  name: string;
  spreadsheet_url: string | null;
  bait_messages: string[];
  min_delay_seconds: number;
  max_delay_seconds: number;
  allowed_hours_start: string;
  allowed_hours_end: string;
  allowed_days: number[];
  status: CampaignStatus;
  created_at: string;
  updated_at: string;
  steps?: CampaignStep[];
  recipients?: CampaignRecipient[];
}

export interface CampaignStep {
  id: string;
  campaign_id: string;
  step_order: number;
  message_text: string;
  media_url: string | null;
  media_type: MediaType;
  file_name: string | null;
  mime_type: string | null;
  created_at: string;
}

export interface CampaignRecipient {
  id: string;
  campaign_id: string;
  phone_number: string;
  custom_variables: Record<string, unknown>;
  status: string;
  sent_at: string | null;
  delivered_at: string | null;
  read_at: string | null;
  replied_at: string | null;
  error_message: string | null;
  created_at: string;
}

export interface LocalChat {
  id: string;
  customerName: string;
  customerJid: string;
  lastMessage: string;
  updatedAt: number;
  status: ConversationStatus;
  messages?: LocalMessage[];
}

export interface LocalMessage {
  id: string;
  sender: 'customer' | 'ia' | 'agent';
  content: string;
  mediaType: MediaType;
  timestamp: number;
  isDeleted?: boolean;
}

export interface BaitMessage {
  text: string;
  variables: string[];
}

export interface ApiConfig {
  baseUrl: string;
  apiKey: string;
  instanceId: string;
}
