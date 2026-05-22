/**
 * ZEUS SAAS - IndexedDB Local Cache
 * Armazena conversas e mensagens localmente para acesso instantâneo
 */
import { useState, useEffect, useCallback } from 'react';
import type { LocalChat, LocalMessage } from '@/types/zeus';

const DB_NAME = 'ZeusBrowserStorage';
const DB_VERSION = 1;

class ZeusDB {
  private db: IDBDatabase | null = null;

  async open(): Promise<void> {
    return new Promise((resolve, reject) => {
      const request = indexedDB.open(DB_NAME, DB_VERSION);
      
      request.onerror = () => reject(request.error);
      request.onsuccess = () => {
        this.db = request.result;
        resolve();
      };
      
      request.onupgradeneeded = (event) => {
        const db = (event.target as IDBOpenDBRequest).result;
        
        if (!db.objectStoreNames.contains('chats')) {
          const chatStore = db.createObjectStore('chats', { keyPath: 'id' });
          chatStore.createIndex('customerJid', 'customerJid', { unique: false });
          chatStore.createIndex('status', 'status', { unique: false });
          chatStore.createIndex('updatedAt', 'updatedAt', { unique: false });
        }
        
        if (!db.objectStoreNames.contains('messages')) {
          const msgStore = db.createObjectStore('messages', { keyPath: 'id', autoIncrement: true });
          msgStore.createIndex('chatId', 'chatId', { unique: false });
          msgStore.createIndex('timestamp', 'timestamp', { unique: false });
        }
      };
    });
  }

  async saveChat(chat: LocalChat): Promise<void> {
    if (!this.db) await this.open();
    return new Promise((resolve, reject) => {
      const tx = this.db!.transaction('chats', 'readwrite');
      const store = tx.objectStore('chats');
      const request = store.put(chat);
      request.onsuccess = () => resolve();
      request.onerror = () => reject(request.error);
    });
  }

  async getAllChats(): Promise<LocalChat[]> {
    if (!this.db) await this.open();
    return new Promise((resolve, reject) => {
      const tx = this.db!.transaction('chats', 'readonly');
      const store = tx.objectStore('chats');
      const request = store.index('updatedAt').openCursor(null, 'prev');
      const chats: LocalChat[] = [];
      
      request.onsuccess = (event) => {
        const cursor = (event.target as IDBRequest).result;
        if (cursor) {
          chats.push(cursor.value);
          cursor.continue();
        } else {
          resolve(chats);
        }
      };
      request.onerror = () => reject(request.error);
    });
  }

  async getChatById(id: string): Promise<LocalChat | null> {
    if (!this.db) await this.open();
    return new Promise((resolve, reject) => {
      const tx = this.db!.transaction('chats', 'readonly');
      const store = tx.objectStore('chats');
      const request = store.get(id);
      request.onsuccess = () => resolve(request.result || null);
      request.onerror = () => reject(request.error);
    });
  }

  async updateChatStatus(id: string, status: LocalChat['status']): Promise<void> {
    const chat = await this.getChatById(id);
    if (chat) {
      chat.status = status;
      chat.updatedAt = Date.now();
      await this.saveChat(chat);
    }
  }

  async deleteChat(id: string): Promise<void> {
    if (!this.db) await this.open();
    return new Promise((resolve, reject) => {
      const tx = this.db!.transaction('chats', 'readwrite');
      const store = tx.objectStore('chats');
      const request = store.delete(id);
      request.onsuccess = () => resolve();
      request.onerror = () => reject(request.error);
    });
  }

  async clearAllChats(): Promise<void> {
    if (!this.db) await this.open();
    return new Promise((resolve, reject) => {
      const tx = this.db!.transaction('chats', 'readwrite');
      const store = tx.objectStore('chats');
      const request = store.clear();
      request.onsuccess = () => resolve();
      request.onerror = () => reject(request.error);
    });
  }

  async saveMessage(chatId: string, message: LocalMessage): Promise<void> {
    if (!this.db) await this.open();
    return new Promise((resolve, reject) => {
      const tx = this.db!.transaction('messages', 'readwrite');
      const store = tx.objectStore('messages');
      const request = store.put({ ...message, chatId });
      request.onsuccess = () => resolve();
      request.onerror = () => reject(request.error);
    });
  }

  async getMessagesForChat(chatId: string): Promise<LocalMessage[]> {
    if (!this.db) await this.open();
    return new Promise((resolve, reject) => {
      const tx = this.db!.transaction('messages', 'readonly');
      const store = tx.objectStore('messages');
      const index = store.index('timestamp');
      const request = index.openCursor();
      const messages: LocalMessage[] = [];
      
      request.onsuccess = (event) => {
        const cursor = (event.target as IDBRequest).result;
        if (cursor) {
          if (cursor.value.chatId === chatId) {
            messages.push(cursor.value);
          }
          cursor.continue();
        } else {
          resolve(messages);
        }
      };
      request.onerror = () => reject(request.error);
    });
  }

  async clearAllMessages(): Promise<void> {
    if (!this.db) await this.open();
    return new Promise((resolve, reject) => {
      const tx = this.db!.transaction('messages', 'readwrite');
      const store = tx.objectStore('messages');
      const request = store.clear();
      request.onsuccess = () => resolve();
      request.onerror = () => reject(request.error);
    });
  }
}

const db = new ZeusDB();

export function useIndexedDB() {
  const [isReady, setIsReady] = useState(false);

  useEffect(() => {
    db.open().then(() => setIsReady(true)).catch(console.error);
  }, []);

  const syncChatsFromAPI = useCallback(async (apiChats: any[]) => {
    await db.clearAllChats();
    for (const chat of apiChats) {
      await db.saveChat({
        id: chat.id,
        customerName: chat.customer_name || 'Contacto WhatsApp',
        customerJid: chat.customer_jid,
        lastMessage: '',
        updatedAt: new Date(chat.updated_at).getTime(),
        status: chat.status as any,
      });
    }
  }, []);

  const saveChatMessage = useCallback(async (chatId: string, message: LocalMessage) => {
    await db.saveMessage(chatId, message);
    const chat = await db.getChatById(chatId);
    if (chat) {
      chat.lastMessage = message.content;
      chat.updatedAt = Date.now();
      await db.saveChat(chat);
    }
  }, []);

  return {
    isReady,
    db,
    syncChatsFromAPI,
    saveChatMessage,
  };
}

export { db };
