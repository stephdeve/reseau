package com.network.manager.controller;

import com.network.manager.model.dto.AuthRequest;
import com.network.manager.model.dto.AuthResponse;
import com.network.manager.service.AuthService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/auth")
@RequiredArgsConstructor
@Tag(name = "Authentication", description = "API d'authentification et d'autorisation")
public class AuthController {

    private final AuthService authService;

    @PostMapping("/register")
    @Operation(summary = "S'inscrire", description = "Créer un nouveau compte utilisateur")
    public ResponseEntity<AuthResponse> register(
            @Valid @RequestBody AuthRequest request
    ) {
        return ResponseEntity.ok(authService.register(request));
    }

    @PostMapping("/login")
    @Operation(summary = "Se connecter", description = "Authentifier un utilisateur et obtenir des jetons d'accès")
    public ResponseEntity<AuthResponse> login(
            @Valid @RequestBody AuthRequest request
    ) {
        return ResponseEntity.ok(authService.authenticate(request));
    }

    @PostMapping("/refresh-token")
    @Operation(summary = "Rafraîchir le token", description = "Obtenir un nouveau jeton d'accès à l'aide d'un jeton de rafraîchissement")
    public ResponseEntity<AuthResponse> refreshToken(
            @RequestHeader(value = "Authorization", required = false) String authorization,
            @RequestBody(required = false) java.util.Map<String, String> body
    ) {
        String token = null;
        if (authorization != null && authorization.startsWith("Bearer ")) {
            token = authorization.substring(7);
        } else if (body != null && body.get("refreshToken") != null) {
            token = body.get("refreshToken");
        }
        if (token == null || token.isBlank()) {
            return ResponseEntity.badRequest().build();
        }
        return ResponseEntity.ok(authService.refreshToken(token));
    }
}
