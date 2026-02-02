import { Client, IMessage, StompSubscription, IFrame } from '@stomp/stompjs';
import SockJS from 'sockjs-client';
import { WS_BASE_URL, AUTH_TOKEN_KEY } from '../config';
import type { WSEvent, Message, User } from '../types';

type WSEventCallback<T> = (data: T) => void;
type WSErrorCallback = (error: { message: string; code: string }) => void;

export class WebSocketService {
  private static instance: WebSocketService;
  private client: Client | null = null;
  private eventCallbacks: Map<string, Set<WSEventCallback<any>>> = new Map();
  private errorCallbacks: Set<WSErrorCallback> = new Set();
  private isConnecting = false;
  private reconnectAttempts = 0;
  private maxReconnectAttempts = 5;
  private reconnectTimeout = 5000; // 5 secondes
  private joinedRooms: Set<string> = new Set();
  private subscriptions: Map<string, StompSubscription> = new Map();

  private constructor() {
    // Ne pas initialiser automatiquement.
    // L'initialisation sera déclenchée par connect() après authentification.
  }

  public static getInstance(): WebSocketService {
    if (!WebSocketService.instance) {
      WebSocketService.instance = new WebSocketService();
    }
    return WebSocketService.instance;
  }

  private initialize(): void {
    if (this.client && this.client.active) return;

    const token = localStorage.getItem(AUTH_TOKEN_KEY);
    if (!token) {
      console.error('Aucun token JWT trouvé pour la connexion WebSocket');
      return;
    }

    this.isConnecting = true;

    try {
      const client = new Client({
        webSocketFactory: () => new SockJS(`${WS_BASE_URL}/ws`),
        reconnectDelay: this.reconnectTimeout,
        connectHeaders: { Authorization: `Bearer ${token}` },
        debug: (str: string) => {
          if (import.meta.env.DEV) console.log('[STOMP]', str);
        },
      });

      client.onConnect = () => {
        this.reconnectAttempts = 0;
        this.triggerEvent('connected', true);
        // Re-souscrire à toutes les conversations jointes
        this.joinedRooms.forEach((id) => this.subscribeToConversation(id));
      };

      client.onStompError = (frame: IFrame) => {
        console.error('STOMP error', frame.headers['message'], frame.body);
        this.handleError({ message: frame.headers['message'] || 'STOMP error', code: 'stomp_error' });
      };

      client.onWebSocketClose = () => {
        this.triggerEvent('connected', false);
        this.handleReconnect();
      };

      client.onWebSocketError = (ev: Event) => {
        console.error('WebSocket error', ev);
        this.handleError({ message: 'Erreur WebSocket', code: 'ws_error' });
        this.triggerEvent('connected', false);
      };

      this.client = client;
      this.client.activate();
    } catch (error) {
      console.error('Erreur lors de l\'initialisation de la connexion WebSocket:', error);
      this.handleError({ message: 'Impossible de se connecter au serveur de messagerie', code: 'connection_error' });
    } finally {
      this.isConnecting = false;
    }
  }

  private subscribeToConversation(conversationId: string) {
    if (!this.client || !this.client.connected) return;
    // Unsubscribe if already
    this.unsubscribeFromConversation(conversationId);

    const sub1 = this.client.subscribe(`/topic/chat/${conversationId}`, (msg: IMessage) => {
      try {
        const p = JSON.parse(msg.body);
        // Normaliser: backend snake_case -> frontend camelCase structure
        const normalized = {
          id: p.id,
          conversationId: p.conversation_id ?? conversationId,
          senderId: p.sender_id,
          content: p.content,
          type: (p.message_type || 'text') as any,
          status: (p.status || 'sent') as any,
          replyToId: p.reply_to_id,
          createdAt: p.created_at,
          updatedAt: p.updated_at,
          metadata: p.metadata,
        };
        this.triggerEvent('message', normalized);
      } catch (e) {
        console.warn('Message parse error', e);
      }
    });

    const sub2 = this.client.subscribe(`/topic/chat/${conversationId}/typing`, (msg: IMessage) => {
      try {
        const payload = JSON.parse(msg.body);
        const isTyping = String(payload.typing).toLowerCase() === 'true';
        const userId = payload.userId;
        this.triggerEvent('typing', { conversationId, userId, isTyping });
      } catch (e) {
        // Silencieux
      }
    });

    // Conserver la subscription par conversation (on stocke la principale)
    this.subscriptions.set(conversationId, sub1);
  }

  private unsubscribeFromConversation(conversationId: string) {
    const sub = this.subscriptions.get(conversationId);
    if (sub) {
      try { sub.unsubscribe(); } catch {}
      this.subscriptions.delete(conversationId);
    }
  }

  private handleReconnect(): void {
    if (this.reconnectAttempts < this.maxReconnectAttempts) {
      this.reconnectAttempts++;
      const delay = this.reconnectTimeout * this.reconnectAttempts;
      console.log(`Tentative de reconnexion ${this.reconnectAttempts}/${this.maxReconnectAttempts} dans ${delay}ms`);
      setTimeout(() => {
        if (this.client && !this.client.active) {
          this.client.activate();
        }
      }, delay);
    } else {
      this.handleError({ message: 'Impossible de se reconnecter au serveur. Veuillez rafraîchir la page.', code: 'reconnect_failed' });
    }
  }

  private triggerEvent<T>(event: string, data: T): void {
    const callbacks = this.eventCallbacks.get(event);
    if (callbacks) {
      callbacks.forEach((callback) => callback(data));
    }
  }

  private handleError(error: { message: string; code: string }): void {
    console.error('Erreur WebSocket:', error);
    this.errorCallbacks.forEach((callback) => callback(error));
  }

  // Méthodes publiques
  public connect(): void {
    if (!this.client || !this.client.active) {
      this.initialize();
    }
  }

  public isConnected(): boolean {
    return !!(this.client && this.client.connected);
  }

  public disconnect(): void {
    if (this.client) {
      try { this.client.deactivate(); } catch {}
      this.triggerEvent('connected', false);
    }
  }

  public joinConversation(conversationId: string): void {
    this.joinedRooms.add(conversationId);
    if (this.client && this.client.connected) {
      this.subscribeToConversation(conversationId);
    } else {
      this.connect();
    }
  }

  public leaveConversation(conversationId: string): void {
    this.joinedRooms.delete(conversationId);
    this.unsubscribeFromConversation(conversationId);
  }

  public sendMessage(message: Omit<Message, 'id' | 'createdAt' | 'updatedAt' | 'status' | 'sender'>): void {
    if (!this.client || !this.client.connected) {
      console.error('Impossible d\'envoyer le message: connexion WebSocket non établie');
      this.handleError({ message: 'Impossible d\'envoyer le message. Vérifiez votre connexion Internet.', code: 'send_message_failed' });
      return;
    }
    const conversationId = (message as any).conversationId as string;
    const type = ((message as any).type as string) || 'text';
    const meta = (message as any).metadata as { url?: string } | undefined;
    const contentToSend = type !== 'text' && meta?.url ? meta.url : (message as any).content;
    const payload = {
      conversationId,
      content: contentToSend,
      messageType: type,
      replyToId: (message as any).replyToId,
    };
    this.client.publish({ destination: `/app/chat/${conversationId}/send`, body: JSON.stringify(payload) });
    try {
      const createdAt = (message as any).createdAt || new Date().toISOString();
      const senderId = (message as any).senderId;
      this.triggerEvent('conversation_updated', { conversationId, lastMessage: { content: (message as any).content, createdAt }, senderId });
    } catch {}
  }

  public sendTypingIndicator(conversationId: string, isTyping: boolean): void {
    if (!this.client || !this.client.connected) return;
    this.client.publish({ destination: `/app/chat/${conversationId}/typing`, body: String(isTyping) });
  }

  public sendReadReceipt(_messageId: string, _conversationId: string): void {
    // Non implémenté côté serveur STOMP pour le moment
  }

  // Gestion des abonnements aux événements
  public on<T>(event: string, callback: WSEventCallback<T>): () => void {
    if (!this.eventCallbacks.has(event)) {
      this.eventCallbacks.set(event, new Set());
    }
    
    const callbacks = this.eventCallbacks.get(event)!;
    callbacks.add(callback);
    
    return () => {
      callbacks.delete(callback);
      if (callbacks.size === 0) {
        this.eventCallbacks.delete(event);
      }
    };
  }

  public onError(callback: WSErrorCallback): () => void {
    this.errorCallbacks.add(callback);
    
    return () => {
      this.errorCallbacks.delete(callback);
    };
  }

  // Événements spécifiques
  public onMessage(callback: WSEventCallback<Message>): () => void {
    return this.on<Message>('message', callback);
  }

  public onTyping(callback: WSEventCallback<{ userId: string; conversationId: string; isTyping: boolean }>): () => void {
    return this.on('typing', callback);
  }

  public onReadReceipt(callback: WSEventCallback<{ messageId: string; userId: string; readAt: string }>): () => void {
    return this.on('read_receipt', callback);
  }

  public onUserOnline(callback: WSEventCallback<{ userId: string; isOnline: boolean; lastSeen?: string }>): () => void {
    return this.on('user_online', callback);
  }

  public onUserOnlineBatch(callback: WSEventCallback<{ userIds: string[] }>): () => void {
    return this.on('user_online_batch', callback);
  }
}

export const webSocketService = WebSocketService.getInstance();
