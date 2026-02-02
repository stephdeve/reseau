package com.network.manager.repository;

import com.network.manager.model.entity.Conversation;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.util.List;

public interface ConversationRepository extends JpaRepository<Conversation, Long> {

    @Query("select distinct c from Conversation c join c.participants p where p.user.id = :userId order by c.updatedAt desc")
    List<Conversation> findUserConversations(@Param("userId") Long userId);
}
