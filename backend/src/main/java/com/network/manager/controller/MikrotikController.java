package com.network.manager.controller;

import com.network.manager.service.MikrotikService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.security.SecurityRequirement;
import io.swagger.v3.oas.annotations.tags.Tag;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/v1/mikrotik")
@RequiredArgsConstructor
@Tag(name = "MikroTik", description = "Gestion du routeur MikroTik")
@SecurityRequirement(name = "bearerAuth")
@PreAuthorize("hasRole('ROLE_ADMIN') or hasRole('ROLE_NETWORK_ADMIN')")
public class MikrotikController {

    private final MikrotikService mikrotikService;

    @GetMapping("/status")
    @Operation(summary = "État du routeur", description = "Récupère l'état actuel du routeur MikroTik")
    public ResponseEntity<Map<String, Object>> getRouterStatus() {
        return ResponseEntity.ok(mikrotikService.getRouterStatus());
    }

    @GetMapping("/interfaces")
    @Operation(summary = "Interfaces réseau", description = "Récupère la liste des interfaces réseau du routeur")
    public ResponseEntity<List<Map<String, String>>> getInterfaces() {
        return ResponseEntity.ok(mikrotikService.getInterfaces());
    }

    @GetMapping("/dhcp-leases")
    @Operation(summary = "Baux DHCP", description = "Récupère la liste des baux DHCP actifs")
    public ResponseEntity<List<Map<String, String>>> getDhcpLeases() {
        return ResponseEntity.ok(mikrotikService.getDhcpLeases());
    }

    @GetMapping("/active-connections")
    @Operation(summary = "Connexions actives", description = "Récupère la liste des connexions réseau actives")
    public ResponseEntity<List<Map<String, String>>> getActiveConnections() {
        return ResponseEntity.ok(mikrotikService.getActiveConnections());
    }

    @PostMapping("/dhcp-lease/block")
    @Operation(summary = "Bloquer un appareil", description = "Bloque un appareil via son adresse MAC dans le DHCP")
    public ResponseEntity<Void> blockDevice(@RequestParam String macAddress) {
        mikrotikService.blockDevice(macAddress);
        return ResponseEntity.ok().build();
    }

    @PostMapping("/dhcp-lease/unblock")
    @Operation(summary = "Débloquer un appareil", description = "Débloque un appareil via son adresse MAC dans le DHCP")
    public ResponseEntity<Void> unblockDevice(@RequestParam String macAddress) {
        mikrotikService.unblockDevice(macAddress);
        return ResponseEntity.ok().build();
    }

    @PostMapping("/firewall/block-ip")
    @Operation(summary = "Bloquer une adresse IP", description = "Ajoute une règle de pare-feu pour bloquer une adresse IP spécifique")
    public ResponseEntity<Void> blockIpAddress(@RequestParam String ipAddress) {
        mikrotikService.blockIpAddress(ipAddress);
        return ResponseEntity.ok().build();
    }

    @PostMapping("/firewall/unblock-ip")
    @Operation(summary = "Débloquer une adresse IP", description = "Supprime la règle de pare-feu bloquant une adresse IP")
    public ResponseEntity<Void> unblockIpAddress(@RequestParam String ipAddress) {
        mikrotikService.unblockIpAddress(ipAddress);
        return ResponseEntity.ok().build();
    }

    @GetMapping("/wireless/clients")
    @Operation(summary = "Clients sans fil", description = "Récupère la liste des clients connectés au réseau sans fil")
    public ResponseEntity<List<Map<String, String>>> getWirelessClients() {
        return ResponseEntity.ok(mikrotikService.getWirelessClients());
    }

    @PostMapping("/wireless/disable")
    @Operation(summary = "Désactiver le Wi-Fi", description = "Désactive l'interface sans-fil du routeur")
    public ResponseEntity<Void> disableWireless() {
        mikrotikService.disableWireless();
        return ResponseEntity.ok().build();
    }

    @PostMapping("/wireless/enable")
    @Operation(summary = "Activer le Wi-Fi", description = "Active l'interface sans-fil du routeur")
    public ResponseEntity<Void> enableWireless() {
        mikrotikService.enableWireless();
        return ResponseEntity.ok().build();
    }

    @PostMapping("/restart")
    @PreAuthorize("hasRole('ROLE_ADMIN')")
    @Operation(summary = "Redémarrer le routeur", description = "Redémarre le routeur MikroTik (Admin uniquement)")
    public ResponseEntity<Void> restartRouter() {
        mikrotikService.restartRouter();
        return ResponseEntity.accepted().build();
    }
}
