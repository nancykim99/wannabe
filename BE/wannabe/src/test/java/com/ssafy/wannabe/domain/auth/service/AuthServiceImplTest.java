package com.ssafy.wannabe.domain.auth.service;

import static org.assertj.core.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.BDDMockito.*;

import java.util.Optional;
import java.util.UUID;
import java.util.concurrent.TimeUnit;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.data.redis.core.RedisTemplate;
import org.springframework.data.redis.core.ValueOperations;
import org.springframework.test.util.ReflectionTestUtils;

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
import com.ssafy.wannabe.domain.user.entity.enums.Role;
import com.ssafy.wannabe.domain.user.repository.UserRepository;
import com.ssafy.wannabe.domain.user.service.UserService;

import io.jsonwebtoken.Claims;

@ExtendWith(MockitoExtension.class)
@DisplayName("AuthServiceImpl 단위 테스트")
class AuthServiceImplTest {

	@Mock
	private GoogleOAuthClient googleOAuthClient;

	@Mock
	private UserService userService;

	@Mock
	private UserRepository userRepository;

	@Mock
	private JwtService jwtService;

	@Mock
	private RedisTemplate<String, String> redisTemplate;

	@Mock
	private ValueOperations<String, String> valueOperations;

	@Mock
	private Claims claims;

	@InjectMocks
	private AuthServiceImpl authService;

	private static final UUID USER_ID = UUID.fromString("aaaaaaaa-0000-0000-0000-000000000001");
	private static final String ACCESS_TOKEN = "access-token-value";
	private static final String REFRESH_TOKEN = "refresh-token-value";

	@BeforeEach
	void setUp() {
		// @Value("${jwt.refresh-expiration}") 로 주입되는 필드를 테스트에서 직접 세팅
		ReflectionTestUtils.setField(authService, "refreshExpiration", 1_209_600_000L);
	}

	private User makeUser() {
		return User.builder()
			.id(USER_ID)
			.provider(OAuthProvider.GOOGLE)
			.providerId("google-123")
			.email("test@example.com")
			.nickname("테스트유저")
			.build();
	}

	// ════════════════════════════════════════════════════════════════════════
	// 1. login()
	// ════════════════════════════════════════════════════════════════════════

	@Nested
	@DisplayName("로그인 (login)")
	class Login {

		@Test
		@DisplayName("정상 로그인 → 토큰 2개 반환 + Redis에 refresh token 저장")
		void login_정상_토큰반환_Redis저장() {
			User user = makeUser();
			OAuthLoginRequest request = new OAuthLoginRequest("google-auth-code");
			GoogleUserInfo userInfo = new GoogleUserInfo("google-123", "test@example.com", "테스트유저");

			given(googleOAuthClient.getUserInfo("google-auth-code")).willReturn(userInfo);
			given(userService.findOrCreateUser(OAuthProvider.GOOGLE, userInfo)).willReturn(user);
			given(jwtService.generateAccessToken(USER_ID, Role.USER)).willReturn(ACCESS_TOKEN);
			given(jwtService.generateRefreshToken(USER_ID)).willReturn(REFRESH_TOKEN);
			given(redisTemplate.opsForValue()).willReturn(valueOperations);

			TokenResponse response = authService.login(OAuthProvider.GOOGLE, request);

			assertThat(response.accessToken()).isEqualTo(ACCESS_TOKEN);
			assertThat(response.refreshToken()).isEqualTo(REFRESH_TOKEN);

			// "refresh:{userId}" 키로 Redis에 저장됐는지 검증
			verify(valueOperations).set(
				eq("refresh:" + USER_ID),
				eq(REFRESH_TOKEN),
				eq(1_209_600_000L),
				eq(TimeUnit.MILLISECONDS)
			);
		}

		@Test
		@DisplayName("Google OAuth 코드 거절 → INVALID_OAUTH_CODE 예외")
		void login_GoogleOAuth실패_예외() {
			OAuthLoginRequest request = new OAuthLoginRequest("invalid-code");

			given(googleOAuthClient.getUserInfo("invalid-code"))
				.willThrow(new BusinessException(ErrorCode.INVALID_OAUTH_CODE));

			assertThatThrownBy(() -> authService.login(OAuthProvider.GOOGLE, request))
				.isInstanceOf(BusinessException.class)
				.satisfies(e ->
					assertThat(((BusinessException) e).getErrorCode())
						.isEqualTo(ErrorCode.INVALID_OAUTH_CODE));
		}
	}

	// ════════════════════════════════════════════════════════════════════════
	// 2. refresh()
	// ════════════════════════════════════════════════════════════════════════

	@Nested
	@DisplayName("토큰 갱신 (refresh)")
	class Refresh {

		@Test
		@DisplayName("정상 갱신 → 새 토큰 2개 반환 + Redis 업데이트")
		void refresh_정상_새토큰반환_Redis업데이트() {
			String newAccessToken = "new-access-token";
			String newRefreshToken = "new-refresh-token";
			User user = makeUser();
			RefreshRequest request = new RefreshRequest(REFRESH_TOKEN);

			given(jwtService.parseRefreshToken(REFRESH_TOKEN)).willReturn(claims);
			given(claims.getSubject()).willReturn(USER_ID.toString());
			given(redisTemplate.opsForValue()).willReturn(valueOperations);
			given(valueOperations.get("refresh:" + USER_ID)).willReturn(REFRESH_TOKEN);
			given(userRepository.findById(USER_ID)).willReturn(Optional.of(user));
			given(jwtService.generateAccessToken(USER_ID, Role.USER)).willReturn(newAccessToken);
			given(jwtService.generateRefreshToken(USER_ID)).willReturn(newRefreshToken);
			given(jwtService.getAccessExpirationSeconds()).willReturn(3600L);

			AccessTokenResponse response = authService.refresh(request);

			assertThat(response.accessToken()).isEqualTo(newAccessToken);
			assertThat(response.refreshToken()).isEqualTo(newRefreshToken);
			assertThat(response.expiresIn()).isEqualTo(3600L);

			// 새 refresh token 으로 Redis 업데이트됐는지 검증
			verify(valueOperations).set(
				eq("refresh:" + USER_ID),
				eq(newRefreshToken),
				eq(1_209_600_000L),
				eq(TimeUnit.MILLISECONDS)
			);
		}

		@Test
		@DisplayName("Redis에 해당 userId 키 없음 → INVALID_REFRESH_TOKEN 예외")
		void refresh_Redis토큰없음_예외() {
			RefreshRequest request = new RefreshRequest(REFRESH_TOKEN);

			given(jwtService.parseRefreshToken(REFRESH_TOKEN)).willReturn(claims);
			given(claims.getSubject()).willReturn(USER_ID.toString());
			given(redisTemplate.opsForValue()).willReturn(valueOperations);
			given(valueOperations.get("refresh:" + USER_ID)).willReturn(null); // Redis에 없음

			assertThatThrownBy(() -> authService.refresh(request))
				.isInstanceOf(BusinessException.class)
				.satisfies(e ->
					assertThat(((BusinessException) e).getErrorCode())
						.isEqualTo(ErrorCode.INVALID_REFRESH_TOKEN));
		}

		@Test
		@DisplayName("Redis 저장 토큰과 요청 토큰 불일치 → INVALID_REFRESH_TOKEN 예외")
		void refresh_토큰불일치_예외() {
			RefreshRequest request = new RefreshRequest(REFRESH_TOKEN);

			given(jwtService.parseRefreshToken(REFRESH_TOKEN)).willReturn(claims);
			given(claims.getSubject()).willReturn(USER_ID.toString());
			given(redisTemplate.opsForValue()).willReturn(valueOperations);
			given(valueOperations.get("refresh:" + USER_ID)).willReturn("other-token"); // 다른 토큰 저장됨

			assertThatThrownBy(() -> authService.refresh(request))
				.isInstanceOf(BusinessException.class)
				.satisfies(e ->
					assertThat(((BusinessException) e).getErrorCode())
						.isEqualTo(ErrorCode.INVALID_REFRESH_TOKEN));
		}

		@Test
		@DisplayName("userId에 해당하는 유저 없음 → USER_NOT_FOUND 예외")
		void refresh_유저없음_예외() {
			RefreshRequest request = new RefreshRequest(REFRESH_TOKEN);

			given(jwtService.parseRefreshToken(REFRESH_TOKEN)).willReturn(claims);
			given(claims.getSubject()).willReturn(USER_ID.toString());
			given(redisTemplate.opsForValue()).willReturn(valueOperations);
			given(valueOperations.get("refresh:" + USER_ID)).willReturn(REFRESH_TOKEN);
			given(userRepository.findById(USER_ID)).willReturn(Optional.empty()); // DB에 유저 없음

			assertThatThrownBy(() -> authService.refresh(request))
				.isInstanceOf(BusinessException.class)
				.satisfies(e ->
					assertThat(((BusinessException) e).getErrorCode())
						.isEqualTo(ErrorCode.USER_NOT_FOUND));
		}

		@Test
		@DisplayName("만료된 refresh token → EXPIRED_REFRESH_TOKEN 예외 그대로 전달")
		void refresh_만료된토큰_예외전파() {
			RefreshRequest request = new RefreshRequest(REFRESH_TOKEN);

			given(jwtService.parseRefreshToken(REFRESH_TOKEN))
				.willThrow(new BusinessException(ErrorCode.EXPIRED_REFRESH_TOKEN));

			assertThatThrownBy(() -> authService.refresh(request))
				.isInstanceOf(BusinessException.class)
				.satisfies(e ->
					assertThat(((BusinessException) e).getErrorCode())
						.isEqualTo(ErrorCode.EXPIRED_REFRESH_TOKEN));
		}

		@Test
		@DisplayName("변조된 refresh token → INVALID_REFRESH_TOKEN 예외 그대로 전달")
		void refresh_변조된토큰_예외전파() {
			RefreshRequest request = new RefreshRequest(REFRESH_TOKEN);

			given(jwtService.parseRefreshToken(REFRESH_TOKEN))
				.willThrow(new BusinessException(ErrorCode.INVALID_REFRESH_TOKEN));

			assertThatThrownBy(() -> authService.refresh(request))
				.isInstanceOf(BusinessException.class)
				.satisfies(e ->
					assertThat(((BusinessException) e).getErrorCode())
						.isEqualTo(ErrorCode.INVALID_REFRESH_TOKEN));
		}
	}
}
