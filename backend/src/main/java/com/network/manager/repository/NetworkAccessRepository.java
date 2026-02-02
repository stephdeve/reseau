package com.network.manager.repository;

import com.network.manager.model.entity.NetworkAccess;
import com.network.manager.model.entity.User;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import org.springframework.stereotype.Repository;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.List;

@Repository
public interface NetworkAccessRepository extends JpaRepository<NetworkAccess, Long> {
    
    List<NetworkAccess> findByUserId(Long userId);
    
    List<NetworkAccess> findByDeviceId(Long deviceId);
    
    @Query("SELECT na FROM NetworkAccess na WHERE na.user.id = :userId AND na.endTime IS NULL")
    List<NetworkAccess> findActiveSessionsByUserId(@Param("userId") Long userId);
    
    @Query("SELECT na FROM NetworkAccess na WHERE na.device.id = :deviceId AND na.endTime IS NULL")
    List<NetworkAccess> findActiveSessionsByDeviceId(@Param("deviceId") Long deviceId);
    
    @Transactional
    @Modifying
    @Query("UPDATE NetworkAccess na SET na.endTime = :endTime WHERE na.id = :accessId")
    void endSession(@Param("accessId") Long accessId, @Param("endTime") LocalDateTime endTime);
    
    @Query("SELECT COUNT(na) FROM NetworkAccess na WHERE na.user.id = :userId AND na.endTime IS NULL")
    int countActiveSessionsByUserId(@Param("userId") Long userId);
    
    @Query("SELECT COALESCE(SUM(na.dataUsageBytes), 0) FROM NetworkAccess na WHERE na.user.id = :userId AND na.endTime >= :startDate")
    Long getDataUsageByUserSince(@Param("userId") Long userId, @Param("startDate") LocalDateTime startDate);
    
    @Query("SELECT na FROM NetworkAccess na WHERE na.startTime BETWEEN :startDate AND :endDate")
    List<NetworkAccess> findSessionsBetweenDates(
            @Param("startDate") LocalDateTime startDate,
            @Param("endDate") LocalDateTime endDate
    );
}
