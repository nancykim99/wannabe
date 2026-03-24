package com.ssafy.wannabe.domain.auth.service;

import java.util.UUID;

import io.jsonwebtoken.Claims;
import java.util.concurrent.TimeUnit;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.data.redis.core.RedisTemplate;
import org.springframework.stereotype.Service;

import com.ssafy.wannabe.common.exception.BusinessException;
import com.ssafy.wannabe.common.exception.ErrorCode;
import com.ssafy.wannabe.common.jwt.JwtService;
import com.ssafy.wannabe.domain.auth.client.GoogleOAuthClient;
import com.ssafy.wannabe.domain.auth.dto.request.OAuthLoginRequest;
import com.ssafy.wannabe.domain.auth.dto.request.RefreshRequest;
import com.ssafy.wannabe.domain.auth.dto.response.AccessTokenResponse;
import com.ssafy.wannabe.domain.auth.dto.response.TokenResponse;
import com.ssafy.wannabe.domain.user.dto.response.GoogleUserInfo;
import com.ssafy.wannabe.domain.user.entity.User;
import com.ssafy.wannabe.domain.user.entity.enums.OAuthProvider;
import com.ssafy.wannabe.domain.user.repository.UserRepository;
import com.ssafy.wannabe.domain.user.service.UserService;

import lombok.RequiredArgsConstructor;

@Service
@RequiredArgsConstructor
public class AuthServiceImpl implements AuthService {

    private final GoogleOAuthClient googleOAuthClient;
    private final UserService userService;
    private final UserRepository userRepository;
    private final JwtService jwtService;
    private final RedisTemplate<String, String> redisTemplate;

    @Value("${jwt.refresh-expiration}")
    private long refreshExpiration;

    @Override
    public TokenResponse login(OAuthProvider provider, OAuthLoginRequest request) {
        GoogleUserInfo userInfo = googleOAuthClient.getUserInfo(request.idToken());

        User user = userService.findOrCreateUser(provider, userInfo);

        String accessToken = jwtService.generateAccessToken(user.getId(), user.getRole());
        String refreshToken = jwtService.generateRefreshToken(user.getId());

        redisTemplate.opsForValue().set(
                "refresh:" + user.getId(),
                refreshToken,
                refreshExpiration,
                TimeUnit.MILLISECONDS
        );

        return new TokenResponse(user.getId(), accessToken, refreshToken);
    }

    @Override
    public AccessTokenResponse refresh(RefreshRequest request) {
        String refreshToken = request.refreshToken();

        Claims claims = jwtService.parseRefreshToken(refreshToken);

        UUID userId = UUID.fromString(claims.getSubject());

        String stored = redisTemplate.opsForValue().get("refresh:" + userId);
        if (stored == null || !stored.equals(refreshToken)) {
            throw new BusinessException(ErrorCode.INVALID_REFRESH_TOKEN);
        }

        User user = userRepository.findById(userId)
                .orElseThrow(() -> new BusinessException(ErrorCode.USER_NOT_FOUND));

        String newAccessToken = jwtService.generateAccessToken(user.getId(), user.getRole());
        String newRefreshToken = jwtService.generateRefreshToken(user.getId());

        redisTemplate.opsForValue().set(
                "refresh:" + user.getId(),
                newRefreshToken,
                refreshExpiration,
                TimeUnit.MILLISECONDS
        );

        return new AccessTokenResponse(newAccessToken, newRefreshToken, jwtService.getAccessExpirationSeconds());
    }
}
