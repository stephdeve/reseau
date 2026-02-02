package com.network.manager.repository;

import com.network.manager.model.entity.Device;
import com.network.manager.model.entity.User;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import org.springframework.stereotype.Repository;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Optional;

@Repository
public interface DeviceRepository extends JpaRepository<Device, Long> {
    
    List<Device> findByUserId(Long userId);
    
    Optional<Device> findByMacAddress(String macAddress);
    
    boolean existsByMacAddress(String macAddress);
    
    @Query("SELECT d FROM Device d WHERE d.user.id = :userId AND d.isActive = true")
    List<Device> findActiveDevicesByUserId(@Param("userId") Long userId);
    
    @Transactional
    @Modifying
    @Query("UPDATE Device d SET d.isActive = :isActive WHERE d.id = :deviceId")
    void updateDeviceStatus(@Param("deviceId") Long deviceId, @Param("isActive") boolean isActive);
    
    @Transactional
    @Modifying
    @Query("UPDATE Device d SET d.lastSeen = :lastSeen WHERE d.id = :deviceId")
    void updateLastSeen(@Param("deviceId") Long deviceId, @Param("lastSeen") LocalDateTime lastSeen);
    
    @Query("SELECT COUNT(d) > 0 FROM Device d WHERE d.user.id = :userId AND d.macAddress = :macAddress")
    boolean existsByUserIdAndMacAddress(@Param("userId") Long userId, @Param("macAddress") String macAddress);
    
    @Query("SELECT d FROM Device d WHERE d.ipAddress = :ipAddress AND d.isActive = true")
    Optional<Device> findActiveDeviceByIpAddress(@Param("ipAddress") String ipAddress);
}
