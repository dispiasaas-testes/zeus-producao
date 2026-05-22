/**
 * ZEUS SAAS - Main Console Component
 * Unified interface for Chat and Campaign management
 */
import React, { useState, useEffect, useCallback } from 'react';
import { MessageCircle, Megaphone, User, Shield, FileText, Upload, X, ChevronRight, Phone, Clock, AlertTriangle } from 'lucide-react';
import { useIndexedDB } from '@/hooks/useIndexedDB';
import { useZeusAPI } from '@/hooks/useZeusAPI';
import type { Conversation, Message, Campaign, LocalChat, LocalMessage } from '@/types/zeus';
import { db } from '@/hooks/useIndexedDB';

type MenuItem = 'chat' | 'campaign' | 'ocr';

export default function ZeusUnifiedEnterpriseConsole() {
  const [currentMenu, setCurrentMenu] = useState<MenuItem>('chat');
  const [currentUserRole] = useState<'instance_admin' | 'agent'>('instance_admin');
  const { isReady, saveChatMessage } = useIndexedDB();
  const api = useZeusAPI();

  // Chat States
  const [activeChat, setActiveChat] = useState<LocalChat | null>(null);
  const [chats, setChats] = useState<LocalChat[]>([]);
  const [chatFilter, setChatFilter] = useState<'all' | 'required'>('all');
  const [messages, setMessages] = useState<LocalMessage[]>([]);
  const [newMessage, setNewMessage] = useState('');
  const [, setConversationMap] = useState<Record<string, Conversation>>({});

  // Campaign States
  const [campaigns, setCampaigns] = useState<Campaign[]>([]);
  const [campaignName, setCampaignName] = useState('');
  const [baits, setBaits] = useState<string[]>([
    'Oi {{nome}}, tudo bem?',
    'Olá! Consegue falar agora?',
    'Oi! Tem um momento?'
  ]);
  const [newBait, setNewBait] = useState('');
  const [minDelay, setMinDelay] = useState(20);
  const [maxDelay, setMaxDelay] = useState(75);

  // OCR States
  const [ocrFile, setOcrFile] = useState<File | null>(null);
  const [ocrResult, setOcrResult] = useState<any>(null);
  const [dragActive, setDragActive] = useState(false);

  // Load initial data
  useEffect(() => {
    if (!isReady) return;
    loadChats();
    loadCampaigns();
  }, [isReady]);

  const loadChats = useCallback(async () => {
    try {
      const conversations = await api.getConversations();
      const msgPromises = conversations.map((c: Conversation) =>
        api.getMessages(c.id).then((msgs: Message[]) => ({ convId: c.id, messages: msgs }))
      );
      const allMessages = await Promise.all(msgPromises);

      const convMap: Record<string, Conversation> = {};
      const localChats: LocalChat[] = conversations.map((conv: Conversation) => {
        convMap[conv.id] = conv;
        const convMsgs = allMessages.find((m: any) => m.convId === conv.id)?.messages || [];
        const lastMsg = convMsgs[convMsgs.length - 1];

        // Save messages to IndexedDB
        convMsgs.forEach((msg: Message) => {
          db.saveMessage(conv.id, {
            id: msg.id,
            sender: msg.sender_type as any,
            content: msg.content,
            mediaType: msg.media_type as any,
            timestamp: new Date(msg.created_at).getTime(),
            isDeleted: msg.is_deleted,
          });
        });

        return {
          id: conv.id,
          customerName: conv.customer_name,
          customerJid: conv.customer_jid,
          lastMessage: lastMsg?.content || '',
          updatedAt: new Date(conv.updated_at).getTime(),
          status: conv.status as any,
        };
      });

      setConversationMap(convMap);
      setChats(localChats);

      // Sync to IndexedDB
      for (const chat of localChats) {
        await db.saveChat(chat);
      }

      if (localChats.length > 0 && !activeChat) {
        setActiveChat(localChats[0]);
        const msgs = await db.getMessagesForChat(localChats[0].id);
        setMessages(msgs);
      }
    } catch (err) {
      console.error('Error loading chats:', err);
      // Fallback: use empty state
      setChats([]);
    }
  }, [isReady, api]);

  const loadCampaigns = useCallback(async () => {
    try {
      const data = await api.getCampaigns();
      setCampaigns(data || []);
    } catch (err) {
      console.error('Error loading campaigns:', err);
    }
  }, [api]);

  const handleChatSelect = useCallback(async (chat: LocalChat) => {
    setActiveChat(chat);
    const msgs = await db.getMessagesForChat(chat.id);
    setMessages(msgs);
  }, []);

  const toggleChatStatus = useCallback(async (id: string, newStatus: 'ia_active' | 'human_active') => {
    try {
      await api.updateConversationStatus(id, newStatus);
      await db.updateChatStatus(id, newStatus);
      const updated = await db.getAllChats();
      setChats(updated);
      if (activeChat?.id === id) {
        setActiveChat(prev => prev ? { ...prev, status: newStatus } : null);
      }
    } catch (err) {
      console.error('Error updating status:', err);
    }
  }, [api, activeChat]);

  const handleSendMessage = useCallback(async () => {
    if (!newMessage.trim() || !activeChat) return;

    try {
      await api.sendMessage(activeChat.id, newMessage, 'agent');

      const localMsg: LocalMessage = {
        id: `msg_${Date.now()}`,
        sender: 'agent',
        content: newMessage,
        mediaType: 'text',
        timestamp: Date.now(),
      };

      await saveChatMessage(activeChat.id, localMsg);
      setMessages(prev => [...prev, localMsg]);
      setNewMessage('');

      // Update chat list
      const updatedChats = await db.getAllChats();
      setChats(updatedChats);
    } catch (err) {
      console.error('Error sending message:', err);
    }
  }, [newMessage, activeChat, api, saveChatMessage]);

  const handleAddBait = useCallback(() => {
    if (!newBait.trim()) return;
    setBaits(prev => [...prev, newBait.trim()]);
    setNewBait('');
  }, [newBait]);

  const handleRemoveBait = useCallback((idx: number) => {
    setBaits(prev => prev.filter((_, i) => i !== idx));
  }, []);

  const handleCreateCampaign = useCallback(async () => {
    if (!campaignName.trim()) return;
    try {
      await api.createCampaign({
        name: campaignName,
        bait_messages: baits,
        min_delay_seconds: minDelay,
        max_delay_seconds: maxDelay,
      });
      setCampaignName('');
      await loadCampaigns();
    } catch (err) {
      console.error('Error creating campaign:', err);
    }
  }, [campaignName, baits, minDelay, maxDelay, api, loadCampaigns]);

  const handleOCRUpload = useCallback(async () => {
    if (!ocrFile) return;
    try {
      const result = await api.analyzeDocument(ocrFile);
      setOcrResult(result);
    } catch (err) {
      console.error('OCR error:', err);
    }
  }, [ocrFile, api]);

  const handleDrag = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  }, []);

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    if (e.dataTransfer.files?.[0]) {
      setOcrFile(e.dataTransfer.files[0]);
    }
  }, []);

  const filteredChats = chats.filter(c => {
    if (chatFilter === 'required') return c.status === 'human_required';
    return true;
  });

  const statusColors: Record<string, string> = {
    ia_active: 'bg-emerald-100 text-emerald-700',
    human_required: 'bg-orange-100 text-orange-700',
    human_active: 'bg-sky-100 text-sky-700',
  };

  const statusLabels: Record<string, string> = {
    ia_active: 'IA OPERANDO',
    human_required: 'TRANSBORDO',
    human_active: 'CHAT SEU',
  };

  return (
    <div className="flex h-screen w-screen bg-[#dadbd4] p-2 sm:p-4 font-sans antialiased text-[#111b21] overflow-hidden">
      <div className="mx-auto flex h-full w-full max-w-[1680px] bg-[#f0f2f5] shadow-2xl overflow-hidden rounded-lg">
        {/* SIDEBAR */}
        <div className="w-[70px] bg-[#111b21] flex flex-col items-center py-4 justify-between shrink-0 select-none">
          <div className="w-full flex flex-col items-center gap-6">
            <div className="text-white font-black text-xl tracking-wider">Z</div>
            <button
              onClick={() => setCurrentMenu('chat')}
              className={`h-11 w-11 rounded-lg flex items-center justify-center text-lg transition-colors ${
                currentMenu === 'chat' ? 'bg-white/10 text-[#00a884]' : 'text-gray-400 hover:text-white'
              }`}
              title="Central de Atendimento"
            >
              <MessageCircle size={20} />
            </button>
            <button
              onClick={() => setCurrentMenu('campaign')}
              className={`h-11 w-11 rounded-lg flex items-center justify-center text-lg transition-colors ${
                currentMenu === 'campaign' ? 'bg-white/10 text-[#00a884]' : 'text-gray-400 hover:text-white'
              }`}
              title="Disparador em Lote"
            >
              <Megaphone size={20} />
            </button>
            <button
              onClick={() => setCurrentMenu('ocr')}
              className={`h-11 w-11 rounded-lg flex items-center justify-center text-lg transition-colors ${
                currentMenu === 'ocr' ? 'bg-white/10 text-[#00a884]' : 'text-gray-400 hover:text-white'
              }`}
              title="Inteligência Documental"
            >
              <FileText size={20} />
            </button>
          </div>
          <div className="text-[10px] text-gray-500 font-bold uppercase text-center leading-none flex flex-col items-center gap-1">
            <User size={14} />
            {currentUserRole === 'instance_admin' ? 'Admin' : 'Agente'}
          </div>
        </div>

        {/* CHAT INTERFACE */}
        {currentMenu === 'chat' && (
          <div className="flex flex-1 overflow-hidden bg-white animate-in fade-in duration-200">
            {/* Chat List */}
            <div className="w-[360px] sm:w-[400px] border-r border-[#e9edef] flex flex-col bg-white shrink-0">
              <div className="bg-[#f0f2f5] h-[60px] px-4 flex items-center justify-between">
                <span className="font-bold text-sm text-gray-800 flex items-center gap-2">
                  <MessageCircle size={16} className="text-[#00a884]" />
                  Central de Atendimento
                </span>
                <select
                  value={chatFilter}
                  onChange={(e) => setChatFilter(e.target.value as any)}
                  className="p-1 text-xs border border-gray-300 rounded bg-white outline-none"
                >
                  <option value="all">Ver Todos</option>
                  <option value="required">Fila Humana</option>
                </select>
              </div>
              <div className="flex-1 overflow-y-auto">
                {filteredChats.length === 0 && (
                  <div className="flex items-center justify-center h-40 text-gray-400 text-xs">
                    Nenhuma conversa encontrada
                  </div>
                )}
                {filteredChats.map(chat => (
                  <div
                    key={chat.id}
                    onClick={() => handleChatSelect(chat)}
                    className={`flex items-center gap-3 border-b border-[#f0f2f5] px-3 py-3 cursor-pointer transition-colors hover:bg-[#f5f6f6] ${
                      activeChat?.id === chat.id ? 'bg-[#f0f2f5]' : ''
                    }`}
                  >
                    <div className="h-10 w-10 bg-gradient-to-br from-[#00a884] to-[#008f72] rounded-full flex items-center justify-center font-bold text-white text-sm shrink-0">
                      {chat.customerName.charAt(0).toUpperCase()}
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center justify-between">
                        <h4 className="text-xs font-bold truncate text-gray-800">{chat.customerName}</h4>
                        <span className="text-[10px] text-gray-400 font-mono">
                          {new Date(chat.updatedAt).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                        </span>
                      </div>
                      <p className="text-[11px] text-gray-400 truncate mt-0.5">{chat.lastMessage}</p>
                      <div className="mt-1">
                        <span className={`inline-block text-[9px] font-bold px-1.5 py-0.5 rounded ${statusColors[chat.status]}`}>
                          {chat.status === 'human_required' && <span className="animate-pulse inline-block mr-0.5">●</span>}
                          {statusLabels[chat.status]}
                        </span>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Chat Window */}
            {activeChat ? (
              <div className="flex-1 flex flex-col bg-[#efeae2] relative">
                {/* Header */}
                <div className="bg-[#f0f2f5] h-[60px] px-4 border-b border-[#e9edef] flex items-center justify-between shrink-0">
                  <div className="flex items-center gap-3">
                    <div className="h-9 w-9 bg-gradient-to-br from-[#00a884] to-[#008f72] rounded-full flex items-center justify-center font-bold text-white text-sm">
                      {activeChat.customerName.charAt(0).toUpperCase()}
                    </div>
                    <div>
                      <h3 className="text-xs font-bold text-gray-800">{activeChat.customerName}</h3>
                      <p className="text-[10px] text-gray-400 font-mono">{activeChat.customerJid}</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    {activeChat.status === 'human_required' && (
                      <span className="flex items-center gap-1 bg-orange-100 text-orange-700 text-[9px] font-bold px-2 py-1 rounded animate-pulse">
                        <AlertTriangle size={10} />
                        AGUARDANDO ATENDENTE
                      </span>
                    )}
                    {activeChat.status !== 'human_active' ? (
                      <button
                        onClick={() => toggleChatStatus(activeChat.id, 'human_active')}
                        className="bg-[#00a884] hover:bg-[#008f70] text-white text-xs font-semibold px-3 py-1.5 rounded shadow-sm flex items-center gap-1 transition-colors"
                      >
                        <Shield size={12} />
                        Assumir Controlo
                      </button>
                    ) : (
                      <button
                        onClick={() => toggleChatStatus(activeChat.id, 'ia_active')}
                        className="bg-gray-600 hover:bg-gray-700 text-white text-xs font-semibold px-3 py-1.5 rounded shadow-sm flex items-center gap-1 transition-colors"
                      >
                        <Phone size={12} />
                        Devolver para o Robô
                      </button>
                    )}
                  </div>
                </div>

                {/* Messages */}
                <div className="flex-1 overflow-y-auto p-4 space-y-3">
                  {messages.length === 0 && (
                    <div className="flex items-center justify-center h-full text-gray-400 text-xs">
                      Início da conversa
                    </div>
                  )}
                  {messages.map((msg, idx) => (
                    <div
                      key={msg.id || idx}
                      className={`flex w-full ${msg.sender === 'customer' ? 'justify-start' : 'justify-end'}`}
                    >
                      {msg.isDeleted ? (
                        <div className="bg-red-50 text-gray-500 border border-red-200 rounded-lg p-2.5 max-w-[70%] text-xs shadow-sm">
                          <span className="block text-[8px] text-red-600 font-black uppercase mb-1">
                            CONTEÚDO DELETADO
                          </span>
                          <p className="line-through opacity-60">{msg.content}</p>
                        </div>
                      ) : (
                        <div
                          className={`rounded-lg p-2.5 max-w-[70%] text-xs shadow-sm ${
                            msg.sender === 'customer'
                              ? 'bg-white border border-gray-100 text-gray-800'
                              : msg.sender === 'ia'
                              ? 'bg-[#d9fdd3] text-gray-800'
                              : 'bg-[#00a884] text-white'
                          }`}
                        >
                          <div className="flex items-center gap-1 mb-0.5">
                            <span className="text-[8px] font-bold uppercase opacity-60">
                              {msg.sender === 'customer' ? 'Cliente' : msg.sender === 'ia' ? 'IA Zeus' : 'Você'}
                            </span>
                          </div>
                          <p className="text-[12px] leading-relaxed">{msg.content}</p>
                          <span className="text-[9px] opacity-50 mt-1 block text-right">
                            {new Date(msg.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                          </span>
                        </div>
                      )}
                    </div>
                  ))}
                </div>

                {/* Input */}
                <div className="bg-[#f0f2f5] p-3 border-t border-[#e9edef] shrink-0">
                  <div className="flex items-center gap-2">
                    <input
                      type="text"
                      value={newMessage}
                      onChange={(e) => setNewMessage(e.target.value)}
                      onKeyDown={(e) => e.key === 'Enter' && handleSendMessage()}
                      placeholder="Digite uma mensagem..."
                      className="flex-1 bg-white p-2.5 text-xs rounded-lg outline-none border border-gray-200 focus:border-[#00a884] transition-colors"
                    />
                    <button
                      onClick={handleSendMessage}
                      className="bg-[#00a884] hover:bg-[#008f70] text-white h-9 w-9 rounded-full flex items-center justify-center font-bold transition-colors shadow-sm"
                    >
                      <ChevronRight size={18} />
                    </button>
                  </div>
                </div>
              </div>
            ) : (
              <div className="flex-1 flex items-center justify-center bg-[#f8f9fa] text-gray-400 text-xs flex-col gap-2">
                <MessageCircle size={32} className="text-gray-300" />
                Selecione uma conversa para iniciar o atendimento.
              </div>
            )}
          </div>
        )}

        {/* CAMPAIGN INTERFACE */}
        {currentMenu === 'campaign' && (
          <div className="flex-1 overflow-y-auto p-6 bg-white grid grid-cols-1 md:grid-cols-12 gap-6 animate-in fade-in duration-200 select-none">
            {/* Form */}
            <div className="md:col-span-7 space-y-6">
              <div className="border-b border-gray-200 pb-2">
                <h2 className="text-base font-bold text-gray-800 uppercase tracking-wide flex items-center gap-2">
                  <Megaphone size={18} className="text-[#00a884]" />
                  Módulo de Disparos em Lote
                </h2>
                <p className="text-xs text-gray-400 mt-0.5">
                  Configure envios sequenciais massivos utilizando a estratégia de Isqueiro de Engajamento.
                </p>
              </div>

              <div className="space-y-4">
                <div>
                  <label className="block text-xs font-bold text-gray-600 uppercase mb-1">Nome da Campanha</label>
                  <input
                    type="text"
                    value={campaignName}
                    onChange={(e) => setCampaignName(e.target.value)}
                    placeholder="Ex: Lançamento Produto Premium"
                    className="w-full p-2.5 text-xs border border-gray-300 rounded outline-none focus:border-[#00a884] transition-colors"
                  />
                </div>

                {/* Bait Configuration */}
                <div className="bg-amber-50/40 border border-amber-200 rounded-lg p-4 space-y-3">
                  <div>
                    <h4 className="text-xs font-black text-amber-800 uppercase flex items-center gap-1">
                      <AlertTriangle size={12} />
                      Configuração do Isqueiro de Engajamento (Anti-Ban)
                    </h4>
                    <p className="text-[11px] text-amber-700 mt-0.5">
                      O Zeus enviará apenas uma dessas frases leves aleatoriamente. O funil multimédia real só começará quando o cliente responder.
                    </p>
                  </div>
                  <div className="flex gap-2">
                    <input
                      type="text"
                      value={newBait}
                      onChange={(e) => setNewBait(e.target.value)}
                      onKeyDown={(e) => e.key === 'Enter' && handleAddBait()}
                      placeholder="Nova frase curta... Ex: Oi {{nome}}, pode me ajudar?"
                      className="flex-1 p-2 text-xs border border-gray-300 rounded bg-white outline-none focus:border-[#00a884]"
                    />
                    <button
                      type="button"
                      onClick={handleAddBait}
                      className="bg-amber-500 hover:bg-amber-600 text-white font-bold text-xs px-3 rounded transition-colors"
                    >
                      Incluir
                    </button>
                  </div>
                  <div className="space-y-1 max-h-[200px] overflow-y-auto">
                    {baits.map((text, idx) => (
                      <div key={idx} className="flex items-center justify-between bg-white border border-amber-100 rounded p-1.5 text-xs font-mono">
                        <span className="truncate text-gray-700">&quot;{text}&quot;</span>
                        <button
                          type="button"
                          onClick={() => handleRemoveBait(idx)}
                          className="text-red-500 font-bold px-1 hover:bg-red-50 rounded"
                        >
                          <X size={12} />
                        </button>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Timing Settings */}
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-bold text-gray-600 uppercase mb-1 flex items-center gap-1">
                      <Clock size={10} />
                      Delay Mínimo (s)
                    </label>
                    <input
                      type="number"
                      value={minDelay}
                      onChange={(e) => setMinDelay(Number(e.target.value))}
                      min={5}
                      max={300}
                      className="w-full p-2 text-xs border border-gray-300 rounded outline-none"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-bold text-gray-600 uppercase mb-1 flex items-center gap-1">
                      <Clock size={10} />
                      Delay Máximo (s)
                    </label>
                    <input
                      type="number"
                      value={maxDelay}
                      onChange={(e) => setMaxDelay(Number(e.target.value))}
                      min={5}
                      max={600}
                      className="w-full p-2 text-xs border border-gray-300 rounded outline-none"
                    />
                  </div>
                </div>

                <button
                  onClick={handleCreateCampaign}
                  disabled={!campaignName.trim() || api.loading}
                  className="w-full bg-[#00a884] hover:bg-[#008f70] disabled:bg-gray-300 text-white font-bold text-xs py-3 rounded transition-colors shadow-sm"
                >
                  {api.loading ? 'Criando...' : 'Criar Campanha'}
                </button>
              </div>

              {/* Campaign List */}
              {campaigns.length > 0 && (
                <div className="border-t border-gray-200 pt-4">
                  <h3 className="text-xs font-bold text-gray-700 uppercase mb-2">Campanhas Ativas</h3>
                  <div className="space-y-2">
                    {campaigns.map((campaign) => (
                      <div key={campaign.id} className="border border-gray-200 rounded-lg p-3 bg-gray-50">
                        <div className="flex items-center justify-between">
                          <span className="text-xs font-bold text-gray-800">{campaign.name}</span>
                          <span className={`text-[9px] font-bold px-2 py-0.5 rounded uppercase ${
                            campaign.status === 'processing' ? 'bg-green-100 text-green-700' :
                            campaign.status === 'paused' ? 'bg-yellow-100 text-yellow-700' :
                            campaign.status === 'draft' ? 'bg-gray-100 text-gray-600' :
                            'bg-blue-100 text-blue-700'
                          }`}>
                            {campaign.status}
                          </span>
                        </div>
                        <div className="flex items-center gap-2 mt-2">
                          <button
                            onClick={() => api.updateCampaignStatus(campaign.id, campaign.status === 'processing' ? 'paused' : 'processing').then(loadCampaigns)}
                            className="text-[10px] bg-white border border-gray-200 px-2 py-1 rounded hover:bg-gray-50 transition-colors"
                          >
                            {campaign.status === 'processing' ? 'Pausar' : 'Iniciar'}
                          </button>
                          <button
                            onClick={() => api.deleteCampaign(campaign.id).then(loadCampaigns)}
                            className="text-[10px] bg-red-50 text-red-600 border border-red-200 px-2 py-1 rounded hover:bg-red-100 transition-colors"
                          >
                            Remover
                          </button>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>

            {/* Risk Widget */}
            <div className="md:col-span-5 space-y-4">
              <div className="border border-gray-200 rounded-lg p-4 bg-white shadow-sm">
                <div className="flex items-center justify-between mb-2">
                  <h4 className="text-xs font-bold text-gray-700 uppercase flex items-center gap-1">
                    <Shield size={12} className="text-amber-500" />
                    Saúde do Número Conectado
                  </h4>
                  <span className="bg-yellow-50 text-yellow-600 border border-yellow-200 text-[9px] font-black px-2 py-0.5 rounded uppercase">
                    Risco Moderado
                  </span>
                </div>
                <div className="w-full bg-gray-100 h-2.5 rounded-full overflow-hidden mb-2">
                  <div className="bg-yellow-500 h-full transition-all duration-500" style={{ width: '45%' }} />
                </div>
                <div className="flex justify-between text-[10px] text-gray-400 font-mono">
                  <span>Score de Risco: 45/100</span>
                  <span>Maturidade: 14 dias</span>
                </div>
                <div className="mt-4 pt-3 border-t border-gray-100 bg-gray-50 p-2 rounded">
                  <span className="text-[10px] font-black text-gray-500 uppercase block mb-1">Diagnóstico Heurístico:</span>
                  <ul className="list-disc pl-4 space-y-1 text-[11px] text-gray-600 leading-tight">
                    <li>Histórico do telemóvel possui profundidade moderada no aparelho.</li>
                    <li>Intervalos randômicos ativos de 20s atenuam o bloqueio de hash.</li>
                    <li>Aviso: Aumente a taxa de resposta dos leads para diminuir o score.</li>
                  </ul>
                </div>
              </div>

              {/* Engagement Flow */}
              <div className="border border-gray-200 rounded-lg p-4 bg-white shadow-sm">
                <h4 className="text-xs font-bold text-gray-700 uppercase mb-3 flex items-center gap-1">
                  <Phone size={12} className="text-[#00a884]" />
                  Fluxo do Isqueiro de Engajamento
                </h4>
                <div className="space-y-2 text-[11px]">
                  <div className="flex items-center gap-2">
                    <div className="w-5 h-5 rounded-full bg-gray-200 text-gray-600 flex items-center justify-center text-[9px] font-bold">1</div>
                    <span className="text-gray-600">Lead em estado <strong>Pending</strong></span>
                  </div>
                  <div className="flex items-center gap-2">
                    <div className="w-5 h-5 rounded-full bg-amber-100 text-amber-700 flex items-center justify-center text-[9px] font-bold">2</div>
                    <span className="text-gray-600">Disparo de frase curta aleatória</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <div className="w-5 h-5 rounded-full bg-blue-100 text-blue-700 flex items-center justify-center text-[9px] font-bold">3</div>
                    <span className="text-gray-600">Aguarda resposta (Webhook passivo)</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <div className="w-5 h-5 rounded-full bg-green-100 text-green-700 flex items-center justify-center text-[9px] font-bold">4</div>
                    <span className="text-gray-600">Cliente responde → Score sobe</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <div className="w-5 h-5 rounded-full bg-[#00a884] text-white flex items-center justify-center text-[9px] font-bold">5</div>
                    <span className="text-gray-600">Funil multimédia é liberado!</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* OCR INTERFACE */}
        {currentMenu === 'ocr' && (
          <div className="flex-1 overflow-y-auto p-6 bg-white animate-in fade-in duration-200">
            <div className="max-w-3xl mx-auto space-y-6">
              <div className="border-b border-gray-200 pb-2">
                <h2 className="text-base font-bold text-gray-800 uppercase tracking-wide flex items-center gap-2">
                  <FileText size={18} className="text-[#00a884]" />
                  Inteligência Documental & OCR
                </h2>
                <p className="text-xs text-gray-400 mt-0.5">
                  Extraia texto e metadados de PDFs, planilhas Excel e imagens automaticamente.
                </p>
              </div>

              {/* Upload Area */}
              <div
                onDragEnter={handleDrag}
                onDragLeave={handleDrag}
                onDragOver={handleDrag}
                onDrop={handleDrop}
                className={`border-2 border-dashed rounded-lg p-8 text-center transition-colors ${
                  dragActive ? 'border-[#00a884] bg-[#f0fdf9]' : 'border-gray-300 bg-gray-50'
                }`}
              >
                <Upload size={32} className="mx-auto text-gray-400 mb-2" />
                <p className="text-xs text-gray-600 font-semibold mb-1">
                  {ocrFile ? ocrFile.name : 'Arraste um arquivo aqui ou clique para selecionar'}
                </p>
                <p className="text-[10px] text-gray-400 mb-3">
                  PDF, XLSX, XLS, CSV, PNG, JPG (máx. 10MB)
                </p>
                <input
                  type="file"
                  onChange={(e) => e.target.files?.[0] && setOcrFile(e.target.files[0])}
                  accept=".pdf,.xlsx,.xls,.csv,.png,.jpg,.jpeg"
                  className="hidden"
                  id="file-upload"
                />
                <label
                  htmlFor="file-upload"
                  className="inline-block bg-[#00a884] hover:bg-[#008f70] text-white text-xs font-bold px-4 py-2 rounded cursor-pointer transition-colors"
                >
                  Selecionar Arquivo
                </label>
                {ocrFile && (
                  <button
                    onClick={handleOCRUpload}
                    disabled={api.loading}
                    className="ml-2 inline-block bg-gray-800 hover:bg-gray-900 text-white text-xs font-bold px-4 py-2 rounded transition-colors disabled:bg-gray-400"
                  >
                    {api.loading ? 'Processando...' : 'Analisar Documento'}
                  </button>
                )}
              </div>

              {/* Result */}
              {ocrResult && (
                <div className="border border-gray-200 rounded-lg p-4 bg-gray-50 space-y-4 animate-in slide-in-from-bottom-2 duration-300">
                  <div className="flex items-center justify-between border-b border-gray-200 pb-2">
                    <h3 className="text-xs font-bold text-gray-700 uppercase">Resultado da Análise</h3>
                    <span className="text-[10px] font-mono text-gray-400">
                      {ocrResult.processing_time_ms}ms | Engine: {ocrResult.engine}
                    </span>
                  </div>

                  <div className="grid grid-cols-2 gap-3">
                    <div className="bg-white p-3 rounded border border-gray-100">
                      <span className="text-[9px] font-bold text-gray-500 uppercase block mb-1">Categoria</span>
                      <span className="text-xs font-semibold text-gray-800">{ocrResult.analysis.category}</span>
                    </div>
                    <div className="bg-white p-3 rounded border border-gray-100">
                      <span className="text-[9px] font-bold text-gray-500 uppercase block mb-1">Confiança</span>
                      <span className="text-xs font-semibold text-[#00a884]">{ocrResult.analysis.confidence_percentage}%</span>
                    </div>
                  </div>

                  <div className="bg-white p-3 rounded border border-gray-100">
                    <span className="text-[9px] font-bold text-gray-500 uppercase block mb-2">Metadados Extraídos</span>
                    <div className="grid grid-cols-2 gap-2 text-[11px]">
                      <div>
                        <span className="text-gray-400">CNPJ/CPF:</span>
                        <span className="ml-1 font-mono text-gray-700">{ocrResult.analysis.extracted_metadata.cnpj_or_cpf_found}</span>
                      </div>
                      <div>
                        <span className="text-gray-400">Valor Total:</span>
                        <span className="ml-1 font-mono text-gray-700">R$ {ocrResult.analysis.extracted_metadata.total_value}</span>
                      </div>
                      <div>
                        <span className="text-gray-400">Data Emissão:</span>
                        <span className="ml-1 font-mono text-gray-700">{ocrResult.analysis.extracted_metadata.issue_date}</span>
                      </div>
                      <div>
                        <span className="text-gray-400">Destinatário:</span>
                        <span className="ml-1 text-gray-700">{ocrResult.analysis.extracted_metadata.recipient_or_customer}</span>
                      </div>
                    </div>
                  </div>

                  <div className="bg-white p-3 rounded border border-gray-100">
                    <span className="text-[9px] font-bold text-gray-500 uppercase block mb-1">Relatório Executivo</span>
                    <p className="text-[11px] text-gray-700 leading-relaxed">{ocrResult.analysis.executive_report}</p>
                  </div>

                  <div className="bg-white p-3 rounded border border-gray-100">
                    <span className="text-[9px] font-bold text-gray-500 uppercase block mb-1">Metadados do Arquivo</span>
                    <div className="text-[10px] font-mono text-gray-500 space-y-0.5">
                      <p>Nome: {ocrResult.file_metadata.original_name}</p>
                      <p>Formato: {ocrResult.file_metadata.detected_format}</p>
                      <p>Tamanho: {(ocrResult.file_metadata.size_bytes / 1024).toFixed(2)} KB</p>
                    </div>
                  </div>
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
