package com.network.manager.repository;

import com.network.manager.model.entity.Participant;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

@Repository
public interface ParticipantRepository extends JpaRepository<Participant, Long> {
    boolean existsByConversation_IdAndUser_Id(Long conversationId, Long userId);
}
