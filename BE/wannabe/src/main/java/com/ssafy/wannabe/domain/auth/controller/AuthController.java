package com.ssafy.wannabe.domain.auth.controller;

import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import com.ssafy.wannabe.domain.auth.dto.request.OAuthLoginRequest;
import com.ssafy.wannabe.domain.auth.dto.response.TokenResponse;
import com.ssafy.wannabe.domain.auth.service.AuthService;

import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;

@RestController
@RequestMapping("/api/v1/auth")
@RequiredArgsConstructor
public class AuthController {

    private final AuthService authService;

    @PostMapping("/oauth2/{provider}/callback")
    public ResponseEntity<TokenResponse> login(
            @PathVariable String provider,
            @RequestBody @Valid OAuthLoginRequest request
    ) {
        TokenResponse tokenResponse = authService.login(provider, request);
        return ResponseEntity.ok(tokenResponse);
    }
}
