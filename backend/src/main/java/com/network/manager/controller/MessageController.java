package com.network.manager.controller;

import com.network.manager.model.dto.MessageDto;
import com.network.manager.model.entity.User;
import com.network.manager.security.SecurityUtils;
import com.network.manager.service.MessageService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.security.SecurityRequirement;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;

import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;

@RestController
@RequestMapping("/messages")
@RequiredArgsConstructor
@Tag(name = "Messages", description = "Gestion des messages")
@SecurityRequirement(name = "bearerAuth")
public class MessageController {

    private final MessageService messageService;
    private final SecurityUtils securityUtils;

    @GetMapping
    @PreAuthorize("isAuthenticated()")
    @Operation(summary = "Lister les messages d'une conversation")
    public ResponseEntity<List<MessageDto>> listMessages(@RequestParam("conversationId") Long conversationId) {
        User current = securityUtils.getCurrentUser();
        return ResponseEntity.ok(messageService.getMessages(conversationId, current.getId()));
    }

    @GetMapping("/{conversationId}")
    @PreAuthorize("isAuthenticated()")
    @Operation(summary = "Lister les messages d'une conversation (par path)")
    public ResponseEntity<List<MessageDto>> listMessagesByPath(@PathVariable Long conversationId) {
        User current = securityUtils.getCurrentUser();
        return ResponseEntity.ok(messageService.getMessages(conversationId, current.getId()));
    }

    @PostMapping
    @PreAuthorize("isAuthenticated()")
    @Operation(summary = "Envoyer un message (REST)")
    public ResponseEntity<MessageDto> sendMessage(@Valid @RequestBody MessageDto dto) {
        MessageDto saved = messageService.saveMessage(String.valueOf(dto.getConversationId()), dto);
        return ResponseEntity.ok(saved);
    }

    @PostMapping("/upload")
    @PreAuthorize("isAuthenticated()")
    @Operation(summary = "Uploader une pièce jointe")
    public ResponseEntity<Map<String, Object>> upload(@RequestParam("file") MultipartFile file) throws Exception {
        String originalName = file.getOriginalFilename() != null ? file.getOriginalFilename() : "file";
        String ext = "";
        int idx = originalName.lastIndexOf('.');
        if (idx != -1) {
            ext = originalName.substring(idx);
        }
        String storedName = UUID.randomUUID() + ext;
        Path uploadDir = Paths.get("uploads", "messages");
        Files.createDirectories(uploadDir);
        Path target = uploadDir.resolve(storedName);
        Files.copy(file.getInputStream(), target);

        String url = "/uploads/messages/" + storedName;
        Map<String, Object> payload = Map.of(
                "url", url,
                "name", originalName,
                "size", file.getSize(),
                "type", file.getContentType() != null ? file.getContentType() : "application/octet-stream"
        );
        return ResponseEntity.ok(payload);
    }
}
