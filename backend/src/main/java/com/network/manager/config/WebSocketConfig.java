package com.network.manager.config;

import org.springframework.context.annotation.Configuration;
import org.springframework.messaging.simp.config.MessageBrokerRegistry;
import org.springframework.web.socket.config.annotation.EnableWebSocketMessageBroker;
import org.springframework.web.socket.config.annotation.StompEndpointRegistry;
import org.springframework.web.socket.config.annotation.WebSocketMessageBrokerConfigurer;

@Configuration
@EnableWebSocketMessageBroker
public class WebSocketConfig implements WebSocketMessageBrokerConfigurer {

    @Override
    public void configureMessageBroker(MessageBrokerRegistry config) {
        // Préfixe pour les destinations que le client peut envoyer
        config.setApplicationDestinationPrefixes("/app");
        
        // Préfixe pour les destinations où le client peut s'abonner
        config.enableSimpleBroker("/topic", "/queue");
        
        // Préfixe pour les messages privés (user-specific)
        config.setUserDestinationPrefix("/user");
    }

    @Override
    public void registerStompEndpoints(StompEndpointRegistry registry) {
        // Point de terminaison WebSocket pour la connexion
        registry.addEndpoint("/ws")
                .setAllowedOriginPatterns("*")
                .withSockJS()
                .setSupressCors(true);
        
        // Point de terminaison alternatif sans SockJS
        registry.addEndpoint("/ws")
                .setAllowedOriginPatterns("*");
    }
}
