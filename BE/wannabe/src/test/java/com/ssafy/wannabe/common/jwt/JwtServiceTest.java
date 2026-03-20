package com.ssafy.wannabe.common.jwt;

import static org.assertj.core.api.Assertions.*;

import java.util.UUID;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;

import com.ssafy.wannabe.common.exception.BusinessException;
import com.ssafy.wannabe.common.exception.ErrorCode;
import com.ssafy.wannabe.domain.user.entity.enums.Role;

import io.jsonwebtoken.Claims;

@DisplayName("JwtService 단위 테스트")
class JwtServiceTest {

    // HMAC-SHA256은 최소 32자(256비트) 이상 필요
    private static final String SECRET = "test-secret-key-for-jwt-service-minimum-32chars!!";
    private static final long ACCESS_EXPIRATION = 3_600_000L;    // 1시간 (ms)
    private static final long REFRESH_EXPIRATION = 1_209_600_000L; // 14일 (ms)

    private static final UUID USER_ID = UUID.fromString("aaaaaaaa-0000-0000-0000-000000000001");

    private JwtService jwtService;

    @BeforeEach
    void setUp() {
        jwtService = new JwtService(SECRET, ACCESS_EXPIRATION, REFRESH_EXPIRATION);
    }

    // ════════════════════════════════════════════════════════════════════════
    // 1. Access Token 생성
    // ════════════════════════════════════════════════════════════════════════

    @Nested
    @DisplayName("Access Token 생성")
    class GenerateAccessToken {

        @Test
        @DisplayName("생성된 토큰에서 userId 추출 시 원본과 일치")
        void generateAccessToken_userId_일치() {
            String token = jwtService.generateAccessToken(USER_ID, Role.USER);

            assertThat(jwtService.getUserId(token)).isEqualTo(USER_ID);
        }

        @Test
        @DisplayName("생성된 토큰에서 role 추출 시 원본과 일치")
        void generateAccessToken_role_일치() {
            String token = jwtService.generateAccessToken(USER_ID, Role.USER);

            assertThat(jwtService.getRole(token)).isEqualTo(Role.USER);
        }
    }

    // ════════════════════════════════════════════════════════════════════════
    // 2. Refresh Token 생성
    // ════════════════════════════════════════════════════════════════════════

    @Nested
    @DisplayName("Refresh Token 생성")
    class GenerateRefreshToken {

        @Test
        @DisplayName("생성된 토큰에서 userId 추출 시 원본과 일치")
        void generateRefreshToken_userId_일치() {
            String token = jwtService.generateRefreshToken(USER_ID);

            Claims claims = jwtService.parseRefreshToken(token);
            assertThat(UUID.fromString(claims.getSubject())).isEqualTo(USER_ID);
        }
    }

    // ════════════════════════════════════════════════════════════════════════
    // 3. 토큰 유효성 검사 (validateToken)
    // ════════════════════════════════════════════════════════════════════════

    @Nested
    @DisplayName("토큰 유효성 검사 (validateToken)")
    class ValidateToken {

        @Test
        @DisplayName("유효한 토큰 → true")
        void validateToken_유효한토큰_true() {
            String token = jwtService.generateAccessToken(USER_ID, Role.USER);

            assertThat(jwtService.validateToken(token)).isTrue();
        }

        @Test
        @DisplayName("만료된 토큰 → false")
        void validateToken_만료된토큰_false() {
            // expiration=0 으로 만들면 생성 즉시 만료된 토큰
            JwtService expiredJwtService = new JwtService(SECRET, 0L, 0L);
            String token = expiredJwtService.generateAccessToken(USER_ID, Role.USER);

            assertThat(jwtService.validateToken(token)).isFalse();
        }

        @Test
        @DisplayName("변조된 토큰 → false")
        void validateToken_변조된토큰_false() {
            String token = jwtService.generateAccessToken(USER_ID, Role.USER);
            // 서명 부분(마지막) 일부를 바꿔서 변조
            String tampered = token.substring(0, token.length() - 5) + "XXXXX";

            assertThat(jwtService.validateToken(tampered)).isFalse();
        }
    }

    // ════════════════════════════════════════════════════════════════════════
    // 4. Refresh Token 파싱 (parseRefreshToken)
    // ════════════════════════════════════════════════════════════════════════

    @Nested
    @DisplayName("Refresh Token 파싱 (parseRefreshToken)")
    class ParseRefreshToken {

        @Test
        @DisplayName("유효한 refresh token → userId 포함 Claims 반환")
        void parseRefreshToken_유효한토큰_Claims반환() {
            String token = jwtService.generateRefreshToken(USER_ID);

            Claims claims = jwtService.parseRefreshToken(token);
            assertThat(UUID.fromString(claims.getSubject())).isEqualTo(USER_ID);
        }

        @Test
        @DisplayName("만료된 refresh token → EXPIRED_REFRESH_TOKEN 예외")
        void parseRefreshToken_만료된토큰_예외() {
            JwtService expiredJwtService = new JwtService(SECRET, 0L, 0L);
            String token = expiredJwtService.generateRefreshToken(USER_ID);

            assertThatThrownBy(() -> jwtService.parseRefreshToken(token))
                    .isInstanceOf(BusinessException.class)
                    .satisfies(e ->
                            assertThat(((BusinessException) e).getErrorCode())
                                    .isEqualTo(ErrorCode.EXPIRED_REFRESH_TOKEN));
        }

        @Test
        @DisplayName("변조된 refresh token → INVALID_REFRESH_TOKEN 예외")
        void parseRefreshToken_변조된토큰_예외() {
            String token = jwtService.generateRefreshToken(USER_ID);
            String tampered = token.substring(0, token.length() - 5) + "XXXXX";

            assertThatThrownBy(() -> jwtService.parseRefreshToken(tampered))
                    .isInstanceOf(BusinessException.class)
                    .satisfies(e ->
                            assertThat(((BusinessException) e).getErrorCode())
                                    .isEqualTo(ErrorCode.INVALID_REFRESH_TOKEN));
        }
    }
}
