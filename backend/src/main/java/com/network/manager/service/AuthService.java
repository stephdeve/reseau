package com.network.manager.service;

import com.network.manager.model.dto.AuthRequest;
import com.network.manager.model.dto.AuthResponse;
import com.network.manager.model.entity.User;
import com.network.manager.model.entity.UserRole;
import com.network.manager.repository.UserRepository;
import com.network.manager.security.JwtService;
import lombok.RequiredArgsConstructor;
import org.springframework.security.authentication.AuthenticationManager;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;

import java.util.HashMap;
import java.util.Map;

@Service
@RequiredArgsConstructor
public class AuthService {

    private final UserRepository userRepository;
    private final PasswordEncoder passwordEncoder;
    private final JwtService jwtService;
    private final AuthenticationManager authenticationManager;

    public AuthResponse register(AuthRequest request) {
        // Vérifier si l'utilisateur existe déjà
        if (userRepository.existsByEmail(request.getEmail())) {
            throw new RuntimeException("Email already in use");
        }

        // Créer un nouvel utilisateur
        var user = User.builder()
                .email(request.getEmail())
                .username(request.getEmail().split("@")[0]) // Utiliser la partie avant @ comme nom d'utilisateur par défaut
                .password(passwordEncoder.encode(request.getPassword()))
                .role(UserRole.ROLE_USER) // Par défaut, un nouvel utilisateur a le rôle USER
                .isActive(true)
                .build();

        // Sauvegarder l'utilisateur
        userRepository.save(user);

        // Générer les tokens
        return generateAuthResponse(user);
    }

    public AuthResponse authenticate(AuthRequest request) {
        // Authentifier l'utilisateur
        authenticationManager.authenticate(
                new UsernamePasswordAuthenticationToken(
                        request.getEmail(),
                        request.getPassword()
                )
        );

        // Récupérer l'utilisateur
        var user = userRepository.findByEmail(request.getEmail())
                .orElseThrow(() -> new RuntimeException("User not found"));

        // Mettre à jour la dernière connexion
        user.setLastLogin(java.time.LocalDateTime.now());
        userRepository.save(user);

        // Générer les tokens
        return generateAuthResponse(user);
    }

    public AuthResponse refreshToken(String refreshToken) {
        // Vérifier le token de rafraîchissement
        String userEmail = jwtService.extractUsername(refreshToken);
        if (userEmail == null) {
            throw new RuntimeException("Invalid refresh token");
        }

        // Vérifier si l'utilisateur existe
        var user = userRepository.findByEmail(userEmail)
                .orElseThrow(() -> new RuntimeException("User not found"));

        // Vérifier si le token est valide
        if (!jwtService.isTokenValid(refreshToken, user)) {
            throw new RuntimeException("Invalid refresh token");
        }

        // Générer de nouveaux tokens
        return generateAuthResponse(user);
    }

    private AuthResponse generateAuthResponse(User user) {
        // Créer les claims supplémentaires si nécessaire
        Map<String, Object> extraClaims = new HashMap<>();
        extraClaims.put("role", user.getRole().name());

        // Générer les tokens
        String accessToken = jwtService.generateToken(extraClaims, user);
        String refreshToken = jwtService.generateRefreshToken(user);

        // Retourner la réponse
        return AuthResponse.builder()
                .accessToken(accessToken)
                .refreshToken(refreshToken)
                .username(user.getUsername())
                .email(user.getEmail())
                .role(user.getRole())
                .expiresIn(jwtService.getJwtExpirationInSeconds())
                .build();
    }
}
