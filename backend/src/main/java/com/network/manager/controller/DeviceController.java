package com.network.manager.controller;

import com.network.manager.model.dto.DeviceDto;
import com.network.manager.service.DeviceService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.security.SecurityRequirement;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api/v1/devices")
@RequiredArgsConstructor
@Tag(name = "Devices", description = "Gestion des appareils réseau")
@SecurityRequirement(name = "bearerAuth")
public class DeviceController {

    private final DeviceService deviceService;

    @GetMapping
    @PreAuthorize("isAuthenticated()")
    @Operation(summary = "Lister les appareils", description = "Récupère la liste des appareils (tous les appareils pour les admins, uniquement ceux de l'utilisateur pour les utilisateurs normaux)")
    public ResponseEntity<Page<DeviceDto>> getAllDevices(Pageable pageable) {
        return ResponseEntity.ok(deviceService.getAllDevices(pageable));
    }

    @GetMapping("/my-devices")
    @PreAuthorize("isAuthenticated()")
    @Operation(summary = "Mes appareils", description = "Récupère la liste des appareils de l'utilisateur connecté")
    public ResponseEntity<Page<DeviceDto>> getMyDevices(Pageable pageable) {
        return ResponseEntity.ok(deviceService.getUserDevices(pageable));
    }

    @GetMapping("/{id}")
    @PreAuthorize("isAuthenticated()")
    @Operation(summary = "Obtenir un appareil par ID", description = "Récupère les détails d'un appareil par son ID")
    public ResponseEntity<DeviceDto> getDeviceById(@PathVariable Long id) {
        return ResponseEntity.ok(deviceService.getDeviceById(id));
    }

    @PostMapping
    @PreAuthorize("isAuthenticated()")
    @Operation(summary = "Enregistrer un nouvel appareil", description = "Enregistre un nouvel appareil pour l'utilisateur connecté")
    public ResponseEntity<DeviceDto> registerDevice(@Valid @RequestBody DeviceDto deviceDto) {
        return ResponseEntity.ok(deviceService.registerDevice(deviceDto));
    }

    @PutMapping("/{id}")
    @PreAuthorize("isAuthenticated()")
    @Operation(summary = "Mettre à jour un appareil", description = "Met à jour les informations d'un appareil")
    public ResponseEntity<DeviceDto> updateDevice(
            @PathVariable Long id,
            @Valid @RequestBody DeviceDto deviceDto
    ) {
        return ResponseEntity.ok(deviceService.updateDevice(id, deviceDto));
    }

    @DeleteMapping("/{id}")
    @PreAuthorize("isAuthenticated()")
    @Operation(summary = "Supprimer un appareil", description = "Supprime un appareil (uniquement pour l'administrateur ou le propriétaire)")
    public ResponseEntity<Void> deleteDevice(@PathVariable Long id) {
        deviceService.deleteDevice(id);
        return ResponseEntity.noContent().build();
    }

    @PutMapping("/{id}/status")
    @PreAuthorize("hasRole('ROLE_ADMIN') or @deviceSecurityService.isDeviceOwner(#id, authentication.principal.id)")
    @Operation(summary = "Mettre à jour le statut d'un appareil", description = "Active ou désactive un appareil")
    public ResponseEntity<Void> updateDeviceStatus(
            @PathVariable Long id,
            @RequestParam boolean active
    ) {
        deviceService.updateDeviceStatus(id, active);
        return ResponseEntity.ok().build();
    }

    @GetMapping("/by-mac/{macAddress}")
    @PreAuthorize("isAuthenticated()")
    @Operation(summary = "Trouver un appareil par adresse MAC", description = "Recherche un appareil par son adresse MAC")
    public ResponseEntity<DeviceDto> getDeviceByMacAddress(@PathVariable String macAddress) {
        return ResponseEntity.ok(deviceService.getDeviceByMacAddress(macAddress));
    }

    @GetMapping("/active")
    @PreAuthorize("hasRole('ROLE_ADMIN')")
    @Operation(summary = "Appareils actifs", description = "Récupère la liste des appareils actuellement connectés (Admin uniquement)")
    public ResponseEntity<Page<DeviceDto>> getActiveDevices(Pageable pageable) {
        return ResponseEntity.ok(deviceService.getActiveDevices(pageable));
    }
}
