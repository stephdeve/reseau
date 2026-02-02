package com.network.manager.config;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.web.cors.CorsConfiguration;
import org.springframework.web.cors.UrlBasedCorsConfigurationSource;
import org.springframework.web.filter.CorsFilter;

import java.util.Arrays;
import java.util.List;

@Configuration
public class CorsConfig {

    @Value("${cors.allowed-origins}")
    private String allowedOrigins;

    @Value("${cors.allowed-methods}")
    private String allowedMethods;

    @Value("${cors.allowed-headers}")
    private String allowedHeaders;

    @Value("${cors.allow-credentials}")
    private boolean allowCredentials;

    @Value("${cors.max-age}")
    private long maxAge;

    @Bean
    public CorsFilter corsFilter() {
        UrlBasedCorsConfigurationSource source = new UrlBasedCorsConfigurationSource();
        CorsConfiguration config = new CorsConfiguration();

        // Configuration des origines autorisées
        List<String> origins = Arrays.asList(allowedOrigins.split(","));
        config.setAllowedOrigins(origins);

        // Configuration des méthodes HTTP autorisées
        config.setAllowedMethods(Arrays.asList(allowedMethods.split(",")));

        // Configuration des en-têtes autorisés
        config.setAllowedHeaders(Arrays.asList(allowedHeaders.split(",")));

        // Autoriser les credentials
        config.setAllowCredentials(allowCredentials);

        // Configuration du temps de mise en cache des pré-vérifications CORS
        config.setMaxAge(maxAge);

        // Appliquer cette configuration à toutes les routes
        source.registerCorsConfiguration("/**", config);

        return new CorsFilter(source);
    }
}
