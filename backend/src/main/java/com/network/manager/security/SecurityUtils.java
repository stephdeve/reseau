package com.network.manager.security;

import com.network.manager.model.entity.User;
import com.network.manager.service.ConversationService;
import lombok.RequiredArgsConstructor;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.stereotype.Component;

import java.util.Objects;

@Component
@RequiredArgsConstructor
public class SecurityUtils {

    private final ConversationService conversationService;

    /**
     * Vérifie si l'utilisateur actuel peut accéder à la conversation spécifiée.
     * @param conversationId L'ID de la conversation
     * @return true si l'accès est autorisé, false sinon
     */
    public boolean canAccessConversation(String conversationId) {
        User currentUser = getCurrentUser();
        if (currentUser == null) {
            return false;
        }
        
        // Les administrateurs peuvent accéder à toutes les conversations
        if (currentUser.getRole().isAdmin()) {
            return true;
        }
        
        // Vérifier si l'utilisateur est un participant de la conversation
        return conversationService.isUserParticipant(conversationId, currentUser.getId());
    }

    /**
     * Récupère l'utilisateur actuellement authentifié.
     * @return L'utilisateur authentifié ou null si non authentifié
     */
    public User getCurrentUser() {
        Authentication authentication = SecurityContextHolder.getContext().getAuthentication();
        if (authentication != null && authentication.getPrincipal() instanceof User) {
            return (User) authentication.getPrincipal();
        }
        return null;
    }

    /**
     * Vérifie si l'utilisateur actuel est un administrateur.
     * @return true si l'utilisateur est un administrateur, false sinon
     */
    public boolean isCurrentUserAdmin() {
        User user = getCurrentUser();
        return user != null && user.getRole().isAdmin();
    }

    /**
     * Vérifie si l'utilisateur actuel est le propriétaire de la ressource.
     * @param ownerId L'ID du propriétaire de la ressource
     * @return true si l'utilisateur est le propriétaire ou un administrateur, false sinon
     */
    public boolean isOwnerOrAdmin(String ownerId) {
        User user = getCurrentUser();
        if (user == null) {
            return false;
        }
        return user.getRole().isAdmin() || Objects.equals(user.getId().toString(), ownerId);
    }
}
