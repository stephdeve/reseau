package com.network.manager.model.dto;

import com.fasterxml.jackson.databind.PropertyNamingStrategies;
import com.fasterxml.jackson.databind.annotation.JsonNaming;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.time.LocalDateTime;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
@JsonNaming(PropertyNamingStrategies.SnakeCaseStrategy.class)
public class MessageDto {
    private Long id;
    private Long conversationId;
    private Long senderId;
    private String content;
    private String messageType;
    private String status;
    private Long replyToId;
    private LocalDateTime createdAt;
    private LocalDateTime updatedAt;
}
