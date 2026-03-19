package com.ssafy.wannabe.domain.auth.controller;

import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import com.ssafy.wannabe.domain.auth.dto.request.OAuthLoginRequest;
import com.ssafy.wannabe.domain.auth.dto.request.RefreshRequest;
import com.ssafy.wannabe.domain.auth.dto.response.AccessTokenResponse;
import com.ssafy.wannabe.domain.auth.dto.response.TokenResponse;
import com.ssafy.wannabe.domain.auth.service.AuthService;
import com.ssafy.wannabe.domain.user.entity.enums.OAuthProvider;

import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;

@RestController
@RequestMapping("/auth")
@RequiredArgsConstructor
public class AuthController {

    private final AuthService authService;

    @PostMapping("/oauth2/{provider}/callback")
    public ResponseEntity<TokenResponse> login(
            @PathVariable String provider,
            @RequestBody @Valid OAuthLoginRequest request
    ) {
        OAuthProvider oAuthProvider = OAuthProvider.from(provider);
        TokenResponse tokenResponse = authService.login(oAuthProvider, request);
        return ResponseEntity.ok(tokenResponse);
    }

    @PostMapping("/refresh")
    public ResponseEntity<AccessTokenResponse> refresh(
            @RequestBody @Valid RefreshRequest request
    ) {
        AccessTokenResponse response = authService.refresh(request);
        return ResponseEntity.ok(response);
    }
}
