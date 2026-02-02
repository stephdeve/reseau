package com.network.manager.service;

import com.network.manager.config.MikrotikConfig;
import com.network.manager.exception.MikrotikConnectionException;
import com.network.manager.exception.MikrotikOperationException;
import jakarta.annotation.PostConstruct;
import jakarta.annotation.PreDestroy;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import me.legrange.mikrotik.ApiConnection;
import me.legrange.mikrotik.MikrotikApiException;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Service;

import java.util.*;
import java.util.concurrent.ConcurrentHashMap;

@Slf4j
@Service
@RequiredArgsConstructor
public class MikrotikService {

    private final MikrotikConfig config;
    private final DeviceService deviceService;
    private final NetworkAccessService networkAccessService;
    
    private ApiConnection connection;
    private boolean connected = false;
    private final Map<String, String> deviceIpCache = new ConcurrentHashMap<>();
    private final Map<String, String> deviceMacCache = new ConcurrentHashMap<>();

    @PostConstruct
    public void init() {
        connect();
        if (config.isAutoSyncDevices()) {
            syncNetworkDevices();
        }
    }

    @PreDestroy
    public void cleanup() {
        disconnect();
    }

    private synchronized void connect() {
        if (connected) return;
        
        try {
            log.info("Connecting to MikroTik router at {}:{}", config.getHost(), config.getPort());
            
            if (config.isUseSsl()) {
                connection = ApiConnection.connectTLS(config.getHost(), config.getPort(), config.getTimeout());
            } else {
                connection = ApiConnection.connect(config.getHost(), config.getPort(), config.getTimeout());
            }
            
            connection.login(config.getUsername(), config.getPassword());
            connected = true;
            log.info("Successfully connected to MikroTik router");
            
        } catch (MikrotikApiException e) {
            connected = false;
            log.error("Failed to connect to MikroTik router: {}", e.getMessage(), e);
            throw new MikrotikConnectionException("Failed to connect to MikroTik router", e);
        }
    }

    private synchronized void disconnect() {
        if (connection != null) {
            try {
                connection.close();
                log.info("Disconnected from MikroTik router");
            } catch (Exception e) {
                log.error("Error disconnecting from MikroTik router: {}", e.getMessage(), e);
            } finally {
                connected = false;
                connection = null;
            }
        }
    }

    private void ensureConnected() {
        if (!connected) {
            connect();
        }
    }

    @Scheduled(fixedDelayString = "${mikrotik.sync-interval:60000}")
    public void syncNetworkDevices() {
        if (!connected) {
            log.warn("Not connected to MikroTik router, skipping device sync");
            return;
        }
        
        try {
            log.debug("Starting network devices synchronization...");
            
            // Récupérer les appareils connectés via DHCP
            List<Map<String, String>> dhcpLeases = executeCommand("/ip/dhcp-server/lease/print");
            
            // Mettre à jour le cache des adresses IP/MAC
            updateDeviceCaches(dhcpLeases);
            
            // Synchroniser avec la base de données
            for (Map<String, String> lease : dhcpLeases) {
                String macAddress = lease.get("mac-address").toUpperCase();
                String ipAddress = lease.get("address");
                String hostName = lease.get("host-name");
                String status = lease.get("status");
                
                if ("bound".equalsIgnoreCase(status) || "leased".equalsIgnoreCase(status)) {
                    deviceService.updateOrCreateDevice(macAddress, ipAddress, hostName);
                }
            }
            
            log.debug("Network devices synchronization completed");
            
        } catch (Exception e) {
            log.error("Error during network devices synchronization: {}", e.getMessage(), e);
            // Tenter de se reconnecter à la prochaine itération
            connected = false;
        }
    }

    private void updateDeviceCaches(List<Map<String, String>> dhcpLeases) {
        deviceIpCache.clear();
        deviceMacCache.clear();
        
        for (Map<String, String> lease : dhcpLeases) {
            String mac = lease.get("mac-address").toUpperCase();
            String ip = lease.get("address");
            
            if (mac != null && ip != null) {
                deviceIpCache.put(ip, mac);
                deviceMacCache.put(mac, ip);
            }
        }
    }

    public Map<String, Object> getRouterStatus() {
        ensureConnected();
        
        try {
            Map<String, Object> status = new HashMap<>();
            
            // Informations système
            List<Map<String, String>> systemInfo = executeCommand("/system/resource/print");
            if (!systemInfo.isEmpty()) {
                status.put("system", systemInfo.get(0));
            }
            
            // Utilisation CPU
            List<Map<String, String>> cpuLoad = executeCommand("/system/resource/print");
            if (!cpuLoad.isEmpty()) {
                status.put("cpu", cpuLoad.get(0));
            }
            
            // Utilisation mémoire
            List<Map<String, String>> memory = executeCommand("/system/resource/print");
            if (!memory.isEmpty()) {
                status.put("memory", memory.get(0));
            }
            
            // Interfaces réseau
            status.put("interfaces", executeCommand("/interface/print"));
            
            // Nombre d'appareils connectés
            status.put("connectedDevices", executeCommand("/ip/dhcp-server/lease/print"));
            
            return status;
            
        } catch (Exception e) {
            throw new MikrotikOperationException("Failed to get router status", e);
        }
    }

    public List<Map<String, String>> getInterfaces() {
        ensureConnected();
        return executeCommand("/interface/print");
    }

    public List<Map<String, String>> getDhcpLeases() {
        ensureConnected();
        return executeCommand("/ip/dhcp-server/lease/print");
    }

    public List<Map<String, String>> getActiveConnections() {
        ensureConnected();
        return executeCommand("/ip/firewall/connection/print");
    }

    public void blockDevice(String macAddress) {
        ensureConnected();
        
        try {
            // Créer une règle de pare-feu pour bloquer l'appareil
            Map<String, String> params = new HashMap<>();
            params.put("chain", "forward");
            params.put("src-mac-address", macAddress);
            params.put("action", "drop");
            params.put("comment", "Blocked by Network Manager");
            
            executeCommand("/ip/firewall/filter/add", params);
            
            // Mettre à jour le statut de l'appareil dans la base de données
            deviceService.updateDeviceStatusByMac(macAddress, false);
            
        } catch (Exception e) {
            throw new MikrotikOperationException("Failed to block device: " + macAddress, e);
        }
    }

    public void unblockDevice(String macAddress) {
        ensureConnected();
        
        try {
            // Trouver et supprimer la règle de blocage
            List<Map<String, String>> rules = executeCommand(
                    "/ip/firewall/filter/print",
                    "?comment=Blocked by Network Manager"
            );
            
            for (Map<String, String> rule : rules) {
                if (macAddress.equalsIgnoreCase(rule.get("src-mac-address"))) {
                    executeCommand("/ip/firewall/filter/remove", 
                            "=.id=" + rule.get(".id"));
                    break;
                }
            }
            
            // Mettre à jour le statut de l'appareil dans la base de données
            deviceService.updateDeviceStatusByMac(macAddress, true);
            
        } catch (Exception e) {
            throw new MikrotikOperationException("Failed to unblock device: " + macAddress, e);
        }
    }

    public void blockIpAddress(String ipAddress) {
        ensureConnected();
        
        try {
            // Vérifier si la règle existe déjà
            List<Map<String, String>> existingRules = executeCommand(
                    "/ip/firewall/address-list/print",
                    "?address=" + ipAddress
            );
            
            if (existingRules.isEmpty()) {
                // Ajouter l'adresse IP à la liste d'adresses bloquées
                Map<String, String> params = new HashMap<>();
                params.put("address", ipAddress);
                params.put("list", "blocked_ips");
                params.put("comment", "Blocked by Network Manager");
                
                executeCommand("/ip/firewall/address-list/add", params);
                
                // Mettre à jour le statut de l'appareil dans la base de données
                String macAddress = deviceIpCache.get(ipAddress);
                if (macAddress != null) {
                    deviceService.updateDeviceStatusByMac(macAddress, false);
                }
            }
            
        } catch (Exception e) {
            throw new MikrotikOperationException("Failed to block IP address: " + ipAddress, e);
        }
    }

    public void unblockIpAddress(String ipAddress) {
        ensureConnected();
        
        try {
            // Trouver et supprimer la règle de blocage
            List<Map<String, String>> rules = executeCommand(
                    "/ip/firewall/address-list/print",
                    "?address=" + ipAddress
            );
            
            for (Map<String, String> rule : rules) {
                if ("blocked_ips".equals(rule.get("list"))) {
                    executeCommand("/ip/firewall/address-list/remove", 
                            "=.id=" + rule.get(".id"));
                    
                    // Mettre à jour le statut de l'appareil dans la base de données
                    String macAddress = deviceIpCache.get(ipAddress);
                    if (macAddress != null) {
                        deviceService.updateDeviceStatusByMac(macAddress, true);
                    }
                    
                    break;
                }
            }
            
        } catch (Exception e) {
            throw new MikrotikOperationException("Failed to unblock IP address: " + ipAddress, e);
        }
    }

    public List<Map<String, String>> getWirelessClients() {
        ensureConnected();
        return executeCommand("/interface/wireless/registration-table/print");
    }

    public void disableWireless() {
        ensureConnected();
        
        try {
            // Désactiver toutes les interfaces sans fil
            List<Map<String, String>> wirelessInterfaces = executeCommand(
                    "/interface/wireless/print",
                    "?disabled=false"
            );
            
            for (Map<String, String> iface : wirelessInterfaces) {
                executeCommand("/interface/wireless/set", 
                        "=.id=" + iface.get(".id"),
                        "=disabled=yes");
            }
            
        } catch (Exception e) {
            throw new MikrotikOperationException("Failed to disable wireless", e);
        }
    }

    public void enableWireless() {
        ensureConnected();
        
        try {
            // Activer toutes les interfaces sans fil désactivées
            List<Map<String, String>> wirelessInterfaces = executeCommand(
                    "/interface/wireless/print",
                    "?disabled=true"
            );
            
            for (Map<String, String> iface : wirelessInterfaces) {
                executeCommand("/interface/wireless/set", 
                        "=.id=" + iface.get(".id"),
                        "=disabled=no");
            }
            
        } catch (Exception e) {
            throw new MikrotikOperationException("Failed to enable wireless", e);
        }
    }

    public void restartRouter() {
        ensureConnected();
        
        try {
            executeCommand("/system/reboot");
        } catch (Exception e) {
            throw new MikrotikOperationException("Failed to restart router", e);
        }
    }

    @SuppressWarnings("unchecked")
    private List<Map<String, String>> executeCommand(String command, String... args) {
        try {
            if (!connected) {
                throw new MikrotikConnectionException("Not connected to MikroTik router");
            }
            
            log.debug("Executing command: {} {}", command, String.join(" ", args));
            List<Map<String, String>> results = new ArrayList<>();
            
            // Exécuter la commande
            List<Map<String, String>> response = connection.execute(command + " " + String.join(" ", args));
            
            // Convertir les résultats dans un format plus facile à manipuler
            for (Map<String, String> item : response) {
                results.add(new HashMap<>(item));
            }
            
            return results;
            
        } catch (Exception e) {
            log.error("Error executing command {}: {}", command, e.getMessage(), e);
            connected = false;
            throw new MikrotikOperationException("Failed to execute command: " + command, e);
        }
    }
}
