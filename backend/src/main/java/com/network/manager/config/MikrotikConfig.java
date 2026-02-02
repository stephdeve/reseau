package com.network.manager.config;

import lombok.Data;
import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.context.annotation.Configuration;

@Data
@Configuration
@ConfigurationProperties(prefix = "mikrotik")
public class MikrotikConfig {
    private String host = "192.168.88.1";
    private int port = 8728;
    private String username = "admin";
    private String password = "";
    private boolean useSsl = false;
    private int timeout = 5000; // en millisecondes
    private boolean autoSyncDevices = true;
    private long syncInterval = 60000; // 1 minute en millisecondes
}
