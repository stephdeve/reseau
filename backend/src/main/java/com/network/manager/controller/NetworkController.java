package com.network.manager.controller;

import com.network.manager.model.dto.NetworkAccessDto;
import com.network.manager.model.dto.NetworkStatisticsDto;
import com.network.manager.service.NetworkAccessService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.security.SecurityRequirement;
import io.swagger.v3.oas.annotations.tags.Tag;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.format.annotation.DateTimeFormat;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;

import java.time.LocalDateTime;

@RestController
@RequestMapping("/api/v1/network")
@RequiredArgsConstructor
@Tag(name = "Network", description = "Gestion et surveillance du réseau")
@SecurityRequirement(name = "bearerAuth")
public class NetworkController {

    private final NetworkAccessService networkAccessService;

    @GetMapping("/statistics")
    @PreAuthorize("hasRole('ROLE_ADMIN') or hasRole('ROLE_NETWORK_ADMIN')")
    @Operation(summary = "Statistiques réseau", description = "Récupère les statistiques globales du réseau")
    public ResponseEntity<NetworkStatisticsDto> getNetworkStatistics() {
        return ResponseEntity.ok(networkAccessService.getNetworkStatistics());
    }

    @GetMapping("/sessions")
    @PreAuthorize("hasRole('ROLE_ADMIN') or hasRole('ROLE_NETWORK_ADMIN')")
    @Operation(summary = "Sessions réseau", description = "Récupère l'historique des sessions réseau avec pagination")
    public ResponseEntity<Page<NetworkAccessDto>> getNetworkSessions(
            @RequestParam(required = false) Long userId,
            @RequestParam(required = false) Long deviceId,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE_TIME) LocalDateTime startDate,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE_TIME) LocalDateTime endDate,
            Pageable pageable
    ) {
        return ResponseEntity.ok(networkAccessService.getNetworkSessions(userId, deviceId, startDate, endDate, pageable));
    }

    @GetMapping("/sessions/active")
    @PreAuthorize("hasRole('ROLE_ADMIN') or hasRole('ROLE_NETWORK_ADMIN')")
    @Operation(summary = "Sessions actives", description = "Récupère la liste des sessions actives")
    public ResponseEntity<Page<NetworkAccessDto>> getActiveSessions(Pageable pageable) {
        return ResponseEntity.ok(networkAccessService.getActiveSessions(pageable));
    }

    @GetMapping("/sessions/{userId}")
    @PreAuthorize("hasRole('ROLE_ADMIN') or (hasRole('ROLE_USER') and #userId == authentication.principal.id)")
    @Operation(summary = "Sessions d'un utilisateur", description = "Récupère l'historique des sessions d'un utilisateur spécifique")
    public ResponseEntity<Page<NetworkAccessDto>> getUserSessions(
            @PathVariable Long userId,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE_TIME) LocalDateTime startDate,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE_TIME) LocalDateTime endDate,
            Pageable pageable
    ) {
        return ResponseEntity.ok(networkAccessService.getUserSessions(userId, startDate, endDate, pageable));
    }

    @GetMapping("/devices/{deviceId}/sessions")
    @PreAuthorize("isAuthenticated()")
    @Operation(summary = "Sessions d'un appareil", description = "Récupère l'historique des sessions d'un appareil spécifique")
    public ResponseEntity<Page<NetworkAccessDto>> getDeviceSessions(
            @PathVariable Long deviceId,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE_TIME) LocalDateTime startDate,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE_TIME) LocalDateTime endDate,
            Pageable pageable
    ) {
        return ResponseEntity.ok(networkAccessService.getDeviceSessions(deviceId, startDate, endDate, pageable));
    }

    @PostMapping("/sessions/end/{sessionId}")
    @PreAuthorize("hasRole('ROLE_ADMIN') or hasRole('ROLE_NETWORK_ADMIN')")
    @Operation(summary = "Terminer une session", description = "Termine manuellement une session réseau active")
    public ResponseEntity<Void> endSession(@PathVariable Long sessionId) {
        networkAccessService.endSession(sessionId);
        return ResponseEntity.ok().build();
    }

    @GetMapping("/dashboard")
    @PreAuthorize("hasRole('ROLE_ADMIN') or hasRole('ROLE_NETWORK_ADMIN')")
    @Operation(summary = "Tableau de bord réseau", description = "Récupère les données pour le tableau de bord d'administration réseau")
    public ResponseEntity<NetworkDashboardDto> getNetworkDashboard() {
        return ResponseEntity.ok(networkAccessService.getNetworkDashboard());
    }

    @GetMapping("/traffic")
    @PreAuthorize("hasRole('ROLE_ADMIN') or hasRole('ROLE_NETWORK_ADMIN')")
    @Operation(summary = "Statistiques de trafic", description = "Récupère les statistiques de trafic réseau agrégées")
    public ResponseEntity<NetworkTrafficStats> getTrafficStats(
            @RequestParam @DateTimeFormat(iso = DateTimeFormat.ISO.DATE_TIME) LocalDateTime start,
            @RequestParam @DateTimeFormat(iso = DateTimeFormat.ISO.DATE_TIME) LocalDateTime end,
            @RequestParam(required = false) String groupBy // hour, day, week, month
    ) {
        return ResponseEntity.ok(networkAccessService.getTrafficStats(start, end, groupBy));
    }
}
