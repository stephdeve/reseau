package com.network.manager.service;

import com.network.manager.exception.ResourceNotFoundException;
import com.network.manager.model.dto.DeviceDto;
import com.network.manager.model.entity.Device;
import com.network.manager.model.entity.User;
import com.network.manager.repository.DeviceRepository;
import com.network.manager.repository.UserRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.List;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
public class DeviceService {

    private final DeviceRepository deviceRepository;
    private final UserRepository userRepository;
    private final NetworkAccessService networkAccessService;

    @Transactional(readOnly = true)
    public DeviceDto getDeviceById(Long id) {
        Device device = deviceRepository.findById(id)
                .orElseThrow(() -> new ResourceNotFoundException("Device not found with id: " + id));
        return convertToDto(device);
    }

    @Transactional(readOnly = true)
    public List<DeviceDto> getDevicesByUserId(Long userId) {
        return deviceRepository.findByUserId(userId).stream()
                .map(this::convertToDto)
                .collect(Collectors.toList());
    }

    @Transactional(readOnly = true)
    public List<DeviceDto> getActiveDevicesByUserId(Long userId) {
        return deviceRepository.findActiveDevicesByUserId(userId).stream()
                .map(this::convertToDto)
                .collect(Collectors.toList());
    }

    @Transactional
    public DeviceDto registerDevice(DeviceDto deviceDto) {
        User user = userRepository.findById(deviceDto.getUserId())
                .orElseThrow(() -> new ResourceNotFoundException("User not found with id: " + deviceDto.getUserId()));

        if (deviceRepository.existsByMacAddress(deviceDto.getMacAddress())) {
            throw new IllegalStateException("Device with MAC address " + deviceDto.getMacAddress() + " is already registered");
        }

        Device device = new Device();
        device.setName(deviceDto.getName());
        device.setMacAddress(deviceDto.getMacAddress().toUpperCase()); // Normalize MAC address
        device.setIpAddress(deviceDto.getIpAddress());
        device.setType(deviceDto.getType());
        device.setActive(true);
        device.setUser(user);
        device.setLastSeen(LocalDateTime.now());

        Device savedDevice = deviceRepository.save(device);
        
        // Enregistrer l'accès réseau initial
        networkAccessService.startNetworkAccess(
                user.getId(), 
                savedDevice.getId(), 
                deviceDto.getIpAddress(), 
                deviceDto.getMacAddress()
        );

        return convertToDto(savedDevice);
    }

    @Transactional
    public DeviceDto updateDevice(Long id, DeviceDto deviceDto) {
        Device device = deviceRepository.findById(id)
                .orElseThrow(() -> new ResourceNotFoundException("Device not found with id: " + id));

        if (deviceDto.getName() != null) {
            device.setName(deviceDto.getName());
        }

        if (deviceDto.getIpAddress() != null && !deviceDto.getIpAddress().equals(device.getIpAddress())) {
            device.setIpAddress(deviceDto.getIpAddress());
            
            // Mettre à jour l'accès réseau actif si l'adresse IP change
            networkAccessService.updateActiveSessionIp(device.getId(), deviceDto.getIpAddress());
        }

        if (deviceDto.getType() != null) {
            device.setType(deviceDto.getType());
        }

        if (deviceDto.getIsActive() != null) {
            device.setActive(deviceDto.getIsActive());
            
            // Si on désactive l'appareil, on termine toutes les sessions actives
            if (!deviceDto.getIsActive()) {
                networkAccessService.endActiveSessionsForDevice(device.getId());
            }
        }

        device.setLastSeen(LocalDateTime.now());
        Device updatedDevice = deviceRepository.save(device);
        return convertToDto(updatedDevice);
    }

    @Transactional
    public void deleteDevice(Long id) {
        Device device = deviceRepository.findById(id)
                .orElseThrow(() -> new ResourceNotFoundException("Device not found with id: " + id));
        
        // Terminer toutes les sessions actives pour cet appareil
        networkAccessService.endActiveSessionsForDevice(id);
        
        deviceRepository.delete(device);
    }

    @Transactional
    public void updateDeviceStatus(Long deviceId, boolean isActive) {
        deviceRepository.updateDeviceStatus(deviceId, isActive);
    }

    @Transactional
    public void updateLastSeen(Long deviceId) {
        deviceRepository.updateLastSeen(deviceId, LocalDateTime.now());
    }

    @Transactional(readOnly = true)
    public boolean isDeviceOwnedByUser(Long deviceId, Long userId) {
        return deviceRepository.existsByIdAndUserId(deviceId, userId);
    }

    private DeviceDto convertToDto(Device device) {
        return DeviceDto.builder()
                .id(device.getId())
                .name(device.getName())
                .macAddress(device.getMacAddress())
                .ipAddress(device.getIpAddress())
                .type(device.getType())
                .isActive(device.isActive())
                .lastSeen(device.getLastSeen())
                .userId(device.getUser().getId())
                .createdAt(device.getCreatedAt())
                .updatedAt(device.getUpdatedAt())
                .build();
    }
}
