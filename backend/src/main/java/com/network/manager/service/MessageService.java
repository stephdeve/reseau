package com.network.manager.service;

import com.network.manager.exception.ResourceNotFoundException;
import com.network.manager.model.dto.MessageDto;
import com.network.manager.model.entity.Conversation;
import com.network.manager.model.entity.Message;
import com.network.manager.model.entity.MessageType;
import com.network.manager.model.entity.User;
import com.network.manager.repository.ConversationRepository;
import com.network.manager.repository.MessageRepository;
import com.network.manager.security.SecurityUtils;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.List;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
public class MessageService {

    private final MessageRepository messageRepository;
    private final ConversationRepository conversationRepository;
    private final ConversationService conversationService;
    private final SecurityUtils securityUtils;

    @Transactional
    public MessageDto saveMessage(String conversationIdStr, MessageDto dto) {
        Long conversationId;
        try {
            conversationId = Long.parseLong(conversationIdStr);
        } catch (NumberFormatException e) {
            throw new ResourceNotFoundException("Invalid conversation id: " + conversationIdStr);
        }

        Conversation conversation = conversationRepository.findById(conversationId)
                .orElseThrow(() -> new ResourceNotFoundException("Conversation not found with id: " + conversationId));

        User sender = securityUtils.getCurrentUser();
        if (sender == null) {
            throw new ResourceNotFoundException("Authenticated user not found");
        }

        Message message = new Message();
        message.setConversation(conversation);
        message.setSender(sender);
        message.setContent(dto.getContent());
        if (dto.getMessageType() != null) {
            try {
                message.setMessageType(MessageType.valueOf(dto.getMessageType().toUpperCase()));
            } catch (IllegalArgumentException ex) {
                message.setMessageType(MessageType.TEXT);
            }
        } else {
            message.setMessageType(MessageType.TEXT);
        }
        Long replyToId = dto.getReplyToId();
        if (replyToId != null) {
            messageRepository.findById(replyToId).ifPresent(message::setReplyTo);
        }

        // Update conversation last activity
        conversation.setLastActivity(LocalDateTime.now());

        Message saved = messageRepository.save(message);
        return toDto(saved);
    }

    @Transactional(readOnly = true)
    public List<MessageDto> getMessages(Long conversationId, Long userId) {
        // Ensure user is participant
        if (!conversationService.isUserParticipant(String.valueOf(conversationId), userId)) {
            throw new ResourceNotFoundException("Conversation not found");
        }
        return messageRepository.findByConversation_IdOrderByCreatedAtAsc(conversationId)
                .stream()
                .map(this::toDto)
                .collect(Collectors.toList());
    }

    private MessageDto toDto(Message m) {
        return MessageDto.builder()
                .id(m.getId())
                .conversationId(m.getConversation().getId())
                .senderId(m.getSender().getId())
                .content(m.getContent())
                .messageType(m.getMessageType() != null ? m.getMessageType().name().toLowerCase() : "text")
                .status("sent")
                .replyToId(m.getReplyTo() != null ? m.getReplyTo().getId() : null)
                .createdAt(m.getCreatedAt())
                .updatedAt(m.getUpdatedAt())
                .build();
    }
}
