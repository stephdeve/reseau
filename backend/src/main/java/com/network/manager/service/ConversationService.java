package com.network.manager.service;

import com.network.manager.exception.ResourceNotFoundException;
import com.network.manager.model.dto.ConversationDto;
import com.network.manager.model.dto.ParticipantDto;
import com.network.manager.model.dto.UserDto;
import com.network.manager.model.entity.Conversation;
import com.network.manager.model.entity.Participant;
import com.network.manager.repository.ConversationRepository;
import com.network.manager.repository.ParticipantRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;
import java.util.Optional;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
public class ConversationService {

    private final ConversationRepository conversationRepository;
    private final ParticipantRepository participantRepository;

    @Transactional(readOnly = true)
    public boolean isUserParticipant(String conversationId, Long userId) {
        try {
            Long id = Long.parseLong(conversationId);
            return participantRepository.existsByConversation_IdAndUser_Id(id, userId);
        } catch (NumberFormatException e) {
            return false;
        }
    }

    @Transactional(readOnly = true)
    public List<ConversationDto> getUserConversations(Long userId) {
        List<Conversation> conversations = conversationRepository.findUserConversations(userId);
        return conversations.stream().map(this::toDto).collect(Collectors.toList());
    }

    @Transactional(readOnly = true)
    public ConversationDto getConversationForUser(Long id, Long userId) {
        if (!participantRepository.existsByConversation_IdAndUser_Id(id, userId)) {
            throw new ResourceNotFoundException("Conversation not found");
        }
        Conversation conversation = conversationRepository.findById(id)
                .orElseThrow(() -> new ResourceNotFoundException("Conversation not found with id: " + id));
        return toDto(conversation);
    }

    @Transactional(readOnly = true)
    public Optional<Conversation> findById(Long id) {
        return conversationRepository.findById(id);
    }

    private ConversationDto toDto(Conversation conversation) {
        return ConversationDto.builder()
                .id(conversation.getId())
                .name(conversation.getName())
                .isGroup(conversation.isGroup())
                .lastActivity(conversation.getLastActivity())
                .createdAt(conversation.getCreatedAt())
                .updatedAt(conversation.getUpdatedAt())
                .participants(conversation.getParticipants() == null ? List.of() : conversation.getParticipants().stream()
                        .map(this::toDto)
                        .collect(Collectors.toList()))
                .build();
    }

    private ParticipantDto toDto(Participant p) {
        UserDto userDto = UserDto.builder()
                .id(p.getUser().getId())
                .username(p.getUser().getUsername())
                .email(p.getUser().getEmail())
                .firstName(p.getUser().getFirstName())
                .lastName(p.getUser().getLastName())
                .role(p.getUser().getRole())
                .isActive(p.getUser().isActive())
                .lastLogin(p.getUser().getLastLogin())
                .createdAt(p.getUser().getCreatedAt())
                .updatedAt(p.getUser().getUpdatedAt())
                .build();

        return ParticipantDto.builder()
                .id(p.getId())
                .userId(p.getUser().getId())
                .conversationId(p.getConversation().getId())
                .user(userDto)
                .username(p.getUser().getUsername())
                .isAdmin(p.isAdmin())
                .build();
    }
}
