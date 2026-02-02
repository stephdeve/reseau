package com.network.manager.controller;

import com.network.manager.model.dto.MessageDto;
import com.network.manager.security.SecurityUtils;
import com.network.manager.service.MessageService;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.messaging.handler.annotation.DestinationVariable;
import org.springframework.messaging.handler.annotation.Header;
import org.springframework.messaging.handler.annotation.MessageMapping;
import org.springframework.messaging.handler.annotation.Payload;
import org.springframework.messaging.simp.SimpMessageHeaderAccessor;
import org.springframework.messaging.simp.SimpMessagingTemplate;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.stereotype.Controller;

import java.security.Principal;
import java.util.Map;

@Slf4j
@Controller
@RequiredArgsConstructor
public class WebSocketController {

    private final SimpMessagingTemplate messagingTemplate;
    private final MessageService messageService;
    private final SecurityUtils securityUtils;

    @MessageMapping("/chat/{conversationId}/send")
    @PreAuthorize("isAuthenticated()")
    public void sendMessage(
            @DestinationVariable String conversationId,
            @Payload MessageDto message,
            Principal principal,
            SimpMessageHeaderAccessor headerAccessor) {
        
        // Vérifier que l'utilisateur est autorisé à envoyer un message à cette conversation
        if (!securityUtils.canAccessConversation(conversationId)) {
            log.warn("Unauthorized access attempt to conversation: {} by user: {}", 
                    conversationId, principal.getName());
            return;
        }
        
        // Enregistrer le message dans la base de données
        MessageDto savedMessage = messageService.saveMessage(conversationId, message);
        
        // Envoyer le message à tous les abonnés de la conversation
        String destination = "/topic/chat/" + conversationId;
        messagingTemplate.convertAndSend(destination, savedMessage);
        
        log.debug("Message sent to conversation {} by user: {}", conversationId, principal.getName());
    }

    @MessageMapping("/chat/{conversationId}/typing")
    @PreAuthorize("isAuthenticated()")
    public void typingStatus(
            @DestinationVariable String conversationId,
            @Payload String typingStatus,
            Principal principal) {
        
        // Notifier les autres utilisateurs que quelqu'un est en train d'écrire
        String destination = "/topic/chat/" + conversationId + "/typing";
        Long userId = securityUtils.getCurrentUser().getId();
        messagingTemplate.convertAndSend(destination,
                Map.of("userId", String.valueOf(userId), "typing", typingStatus));
    }

    @MessageMapping("/notifications/subscribe")
    @PreAuthorize("isAuthenticated()")
    public void subscribeToNotifications(Principal principal) {
        // L'abonnement est géré automatiquement par Spring
        log.debug("User {} subscribed to notifications", principal.getName());
    }
}
