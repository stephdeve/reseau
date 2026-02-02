package com.network.manager.service;

import com.network.manager.exception.ResourceNotFoundException;
import com.network.manager.model.dto.NetworkAccessDto;
import com.network.manager.model.entity.Device;
import com.network.manager.model.entity.NetworkAccess;
import com.network.manager.model.entity.User;
import com.network.manager.repository.DeviceRepository;
import com.network.manager.repository.NetworkAccessRepository;
import com.network.manager.repository.UserRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Duration;
import java.time.LocalDateTime;
import java.util.List;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
public class NetworkAccessService {

    private final NetworkAccessRepository networkAccessRepository;
    private final UserRepository userRepository;
    private final DeviceRepository deviceRepository;

    @Transactional
    public NetworkAccessDto startNetworkAccess(Long userId, Long deviceId, String ipAddress, String macAddress) {
        User user = userRepository.findById(userId)
                .orElseThrow(() -> new ResourceNotFoundException("User not found with id: " + userId));

        Device device = null;
        if (deviceId != null) {
            device = deviceRepository.findById(deviceId)
                    .orElseThrow(() -> new ResourceNotFoundException("Device not found with id: " + deviceId));
        }

        NetworkAccess access = new NetworkAccess();
        access.setUser(user);
        access.setDevice(device);
        access.setStartTime(LocalDateTime.now());
        access.setIpAddress(ipAddress);
        access.setMacAddress(macAddress);
        access.setAccessType(NetworkAccess.AccessType.WIFI); // Par défaut, à adapter selon le type de connexion
        
        NetworkAccess savedAccess = networkAccessRepository.save(access);
        
        // Mettre à jour le dernier accès de l'appareil
        if (device != null) {
            device.setLastSeen(LocalDateTime.now());
            deviceRepository.save(device);
        }
        
        return convertToDto(savedAccess);
    }

    @Transactional
    public void endNetworkAccess(Long accessId) {
        NetworkAccess access = networkAccessRepository.findById(accessId)
                .orElseThrow(() -> new ResourceNotFoundException("Network access not found with id: " + accessId));
        
        if (access.getEndTime() == null) {
            access.setEndTime(LocalDateTime.now());
            // Calculer l'utilisation des données si nécessaire
            // access.setDataUsageBytes(calculateDataUsage(access));
            networkAccessRepository.save(access);
        }
    }

    @Transactional
    public void endActiveSessionsForDevice(Long deviceId) {
        List<NetworkAccess> activeSessions = networkAccessRepository.findActiveSessionsByDeviceId(deviceId);
        LocalDateTime endTime = LocalDateTime.now();
        
        for (NetworkAccess session : activeSessions) {
            session.setEndTime(endTime);
            // Mettre à jour l'utilisation des données si nécessaire
            // session.setDataUsageBytes(calculateDataUsage(session));
        }
        
        networkAccessRepository.saveAll(activeSessions);
    }

    @Transactional
    public void updateActiveSessionIp(Long deviceId, String newIpAddress) {
        List<NetworkAccess> activeSessions = networkAccessRepository.findActiveSessionsByDeviceId(deviceId);
        
        for (NetworkAccess session : activeSessions) {
            session.setIpAddress(newIpAddress);
        }
        
        networkAccessRepository.saveAll(activeSessions);
    }

    @Transactional(readOnly = true)
    public List<NetworkAccessDto> getUserSessions(Long userId) {
        return networkAccessRepository.findByUserId(userId).stream()
                .map(this::convertToDto)
                .collect(Collectors.toList());
    }

    @Transactional(readOnly = true)
    public List<NetworkAccessDto> getDeviceSessions(Long deviceId) {
        return networkAccessRepository.findByDeviceId(deviceId).stream()
                .map(this::convertToDto)
                .collect(Collectors.toList());
    }

    @Transactional(readOnly = true)
    public List<NetworkAccessDto> getActiveSessions() {
        return networkAccessRepository.findByEndTimeIsNull().stream()
                .map(this::convertToDto)
                .collect(Collectors.toList());
    }

    @Transactional(readOnly = true)
    public NetworkStatistics getNetworkStatistics() {
        long totalUsers = userRepository.count();
        long activeSessions = networkAccessRepository.countByEndTimeIsNull();
        long totalDevices = deviceRepository.count();
        
        // Calculer l'utilisation totale des données (en Mo)
        long totalDataUsageMB = networkAccessRepository.sumDataUsageBytes() / (1024 * 1024);
        
        return NetworkStatistics.builder()
                .totalUsers(totalUsers)
                .activeSessions(activeSessions)
                .totalDevices(totalDevices)
                .totalDataUsageMB(totalDataUsageMB)
                .build();
    }

    private NetworkAccessDto convertToDto(NetworkAccess access) {
        long durationSeconds = access.getEndTime() != null ?
                Duration.between(access.getStartTime(), access.getEndTime()).getSeconds() :
                Duration.between(access.getStartTime(), LocalDateTime.now()).getSeconds();
        
        return NetworkAccessDto.builder()
                .id(access.getId())
                .userId(access.getUser().getId())
                .deviceId(access.getDevice() != null ? access.getDevice().getId() : null)
                .startTime(access.getStartTime())
                .endTime(access.getEndTime())
                .durationSeconds(durationSeconds)
                .ipAddress(access.getIpAddress())
                .macAddress(access.getMacAddress())
                .accessType(access.getAccessType())
                .dataUsageBytes(access.getDataUsageBytes())
                .createdAt(access.getCreatedAt())
                .build();
    }
    
    @lombok.Value
    @Builder
    public static class NetworkStatistics {
        long totalUsers;
        long activeSessions;
        long totalDevices;
        long totalDataUsageMB;
    }
}
