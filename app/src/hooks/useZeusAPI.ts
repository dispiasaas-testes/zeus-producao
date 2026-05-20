/**
 * ZEUS SAAS - API Integration Hook
 * Communicates with FastAPI backend
 */
import { useState, useCallback } from 'react';

// Config - usando a API key do seed
const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';
const API_KEY = import.meta.env.VITE_API_KEY || 'z_live_demo_telecom_key_12345';

interface RequestOptions {
  method?: string;
  body?: any;
  headers?: Record<string, string>;
}

export function useZeusAPI() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const request = useCallback(async (endpoint: string, options: RequestOptions = {}) => {
    setLoading(true);
    setError(null);

    try {
      const url = `${API_BASE_URL}${endpoint}`;
      const headers: Record<string, string> = {
        'X-API-Key': API_KEY,
        'Content-Type': 'application/json',
        ...options.headers,
      };

      const config: RequestInit = {
        method: options.method || 'GET',
        headers,
      };

      if (options.body) {
        config.body = typeof options.body === 'string' ? options.body : JSON.stringify(options.body);
      }

      const response = await fetch(url, config);

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || `HTTP ${response.status}`);
      }

      return await response.json();
    } catch (err: any) {
      setError(err.message || 'Erro na comunicação com o servidor');
      throw err;
    } finally {
      setLoading(false);
    }
  }, []);

  // Conversas
  const getConversations = useCallback(() => {
    return request('/v1/conversations');
  }, [request]);

  const getConversation = useCallback((id: string) => {
    return request(`/v1/conversations/${id}`);
  }, [request]);

  const updateConversationStatus = useCallback((id: string, status: string, assignedAgentId?: string) => {
    return request(`/v1/conversations/${id}/status`, {
      method: 'PATCH',
      body: { status, assigned_agent_id: assignedAgentId },
    });
  }, [request]);

  // Mensagens
  const getMessages = useCallback((conversationId: string) => {
    return request(`/v1/conversations/${conversationId}/messages`);
  }, [request]);

  const sendMessage = useCallback((conversationId: string, content: string, senderType: string = 'agent') => {
    return request(`/v1/conversations/${conversationId}/messages`, {
      method: 'POST',
      body: { content, sender_type: senderType },
    });
  }, [request]);

  // Campanhas
  const getCampaigns = useCallback(() => {
    return request('/v1/campaigns');
  }, [request]);

  const createCampaign = useCallback((data: any) => {
    return request('/v1/campaigns', {
      method: 'POST',
      body: data,
    });
  }, [request]);

  const updateCampaignStatus = useCallback((id: string, status: string) => {
    return request(`/v1/campaigns/${id}/status`, {
      method: 'PATCH',
      body: { status },
    });
  }, [request]);

  const deleteCampaign = useCallback((id: string) => {
    return request(`/v1/campaigns/${id}`, { method: 'DELETE' });
  }, [request]);

  // OCR / DocIntel
  const analyzeDocument = useCallback(async (file: File) => {
    setLoading(true);
    try {
      const formData = new FormData();
      formData.append('file', file);

      const response = await fetch(`${API_BASE_URL}/v1/docintel/analyze`, {
        method: 'POST',
        headers: {
          'X-API-Key': API_KEY,
        },
        body: formData,
      });

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }

      return await response.json();
    } catch (err: any) {
      setError(err.message);
      throw err;
    } finally {
      setLoading(false);
    }
  }, []);

  // WhatsApp Webhook
  const sendWebhook = useCallback((data: any) => {
    return request('/v1/webhooks/whatsapp', {
      method: 'POST',
      body: data,
    });
  }, [request]);

  return {
    loading,
    error,
    request,
    getConversations,
    getConversation,
    updateConversationStatus,
    getMessages,
    sendMessage,
    getCampaigns,
    createCampaign,
    updateCampaignStatus,
    deleteCampaign,
    analyzeDocument,
    sendWebhook,
  };
}

export { API_BASE_URL, API_KEY };
