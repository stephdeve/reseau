package com.network.manager.controller;

import com.network.manager.model.dto.ConversationDto;
import com.network.manager.model.entity.User;
import com.network.manager.security.SecurityUtils;
import com.network.manager.service.ConversationService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.security.SecurityRequirement;
import io.swagger.v3.oas.annotations.tags.Tag;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequestMapping("/conversations")
@RequiredArgsConstructor
@Tag(name = "Conversations", description = "Gestion des conversations")
@SecurityRequirement(name = "bearerAuth")
public class ConversationController {

    private final ConversationService conversationService;
    private final SecurityUtils securityUtils;

    @GetMapping({"", "/"})
    @PreAuthorize("isAuthenticated()")
    @Operation(summary = "Lister mes conversations")
    public ResponseEntity<List<ConversationDto>> listMyConversations() {
        User current = securityUtils.getCurrentUser();
        return ResponseEntity.ok(conversationService.getUserConversations(current.getId()));
    }

    @GetMapping("/{id}")
    @PreAuthorize("isAuthenticated()")
    @Operation(summary = "Détails d'une conversation")
    public ResponseEntity<ConversationDto> getConversation(@PathVariable Long id) {
        User current = securityUtils.getCurrentUser();
        return ResponseEntity.ok(conversationService.getConversationForUser(id, current.getId()));
    }
}
