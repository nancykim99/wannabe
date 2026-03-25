package com.ssafy.wannabe.domain.auth.controller;

import static org.mockito.ArgumentMatchers.*;
import static org.mockito.BDDMockito.*;
import static org.mockito.Mockito.reset;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultHandlers.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

import java.util.UUID;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.boot.test.mock.mockito.MockBean;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Import;
import org.springframework.data.jpa.mapping.JpaMetamodelMappingContext;
import org.springframework.http.MediaType;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.annotation.web.configurers.AbstractHttpConfigurer;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.test.web.servlet.MockMvc;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.ssafy.wannabe.common.exception.BusinessException;
import com.ssafy.wannabe.common.exception.ErrorCode;
import com.ssafy.wannabe.common.jwt.JwtService;
import com.ssafy.wannabe.domain.auth.dto.response.AccessTokenResponse;
import com.ssafy.wannabe.domain.auth.dto.response.TokenResponse;
import com.ssafy.wannabe.domain.auth.service.AuthService;

@WebMvcTest(AuthController.class)
@MockBean(JpaMetamodelMappingContext.class)
@Import(AuthControllerTest.TestSecurityConfig.class)
@DisplayName("AuthController 슬라이스 테스트")
class AuthControllerTest {

	/**
	 * 테스트용 Security 설정
	 * - /auth/** 경로는 인증 없이 접근 가능
	 * - CSRF 비활성화 (테스트 편의)
	 */
	@TestConfiguration
	static class TestSecurityConfig {
		@Bean
		public SecurityFilterChain testFilterChain(HttpSecurity http) throws Exception {
			http
				.csrf(AbstractHttpConfigurer::disable)
				.authorizeHttpRequests(auth -> auth
					.requestMatchers("/auth/**").permitAll()
					.anyRequest().permitAll()
				);
			return http.build();
		}
	}

	@Autowired
	private MockMvc mockMvc;

	@Autowired
	private ObjectMapper objectMapper;

	@MockBean
	private JwtService jwtService;

	@MockBean
	private AuthService authService;

	// ════════════════════════════════════════════════════════════════════════
	// 1. 소셜 로그인  POST /auth/oauth2/{provider}/callback
	// ════════════════════════════════════════════════════════════════════════

	@Nested
	@DisplayName("소셜 로그인")
	class Login {

		private static final String URL = "/auth/oauth2/{provider}/callback";

		@BeforeEach
		void setUp() {
			reset(authService);
		}

		@Test
		@DisplayName("정상 요청 → 200 OK, accessToken·refreshToken 반환")
		void login_정상_200반환() throws Exception {
			TokenResponse mockResponse = new TokenResponse(UUID.fromString("00000000-0000-0000-0000-000000000001"), "access-token-value", "refresh-token-value");

			given(authService.login(any(), any())).willReturn(mockResponse);

			mockMvc.perform(post(URL, "google")
					.contentType(MediaType.APPLICATION_JSON)
					.content("""
						{"idToken": "google-id-token"}
						"""))
				.andDo(print())
				.andExpect(status().isOk())
				.andExpect(jsonPath("$.accessToken").value("access-token-value"))
				.andExpect(jsonPath("$.refreshToken").value("refresh-token-value"));
		}

		@Test
		@DisplayName("idToken 필드 누락 → 400 Bad Request")
		void login_idToken_누락_400반환() throws Exception {
			mockMvc.perform(post(URL, "google")
					.contentType(MediaType.APPLICATION_JSON)
					.content("{}"))
				.andDo(print())
				.andExpect(status().isBadRequest())
				.andExpect(jsonPath("$.code").value(400));
		}

		@Test
		@DisplayName("지원하지 않는 provider → 500 Internal Server Error")
		void login_지원하지않는provider_500반환() throws Exception {
			// OAuthProvider.from("kakao") → IllegalArgumentException
			// GlobalExceptionHandler의 Exception 핸들러에서 잡혀 500 반환
			mockMvc.perform(post(URL, "kakao")
					.contentType(MediaType.APPLICATION_JSON)
					.content("""
						{"idToken": "kakao-id-token"}
						"""))
				.andDo(print())
				.andExpect(status().isInternalServerError())
				.andExpect(jsonPath("$.code").value(500));
		}

		@Test
		@DisplayName("유효하지 않은 idToken → 400 Bad Request")
		void login_유효하지않은idToken_400반환() throws Exception {
			given(authService.login(any(), any()))
				.willThrow(new BusinessException(ErrorCode.INVALID_OAUTH_CODE));

			mockMvc.perform(post(URL, "google")
					.contentType(MediaType.APPLICATION_JSON)
					.content("""
						{"idToken": "invalid-id-token"}
						"""))
				.andDo(print())
				.andExpect(status().isBadRequest())
				.andExpect(jsonPath("$.code").value(400));
		}
	}

	// ════════════════════════════════════════════════════════════════════════
	// 2. Access Token 재발급  POST /auth/refresh
	// ════════════════════════════════════════════════════════════════════════

	@Nested
	@DisplayName("Access Token 재발급")
	class Refresh {

		private static final String URL = "/auth/refresh";

		@BeforeEach
		void setUp() {
			reset(authService);
		}

		@Test
		@DisplayName("정상 요청 → 200 OK, 새 토큰 2개와 expiresIn 반환")
		void refresh_정상_200반환() throws Exception {
			AccessTokenResponse mockResponse = new AccessTokenResponse(
				"new-access-token",
				"new-refresh-token",
				3600L
			);

			given(authService.refresh(any())).willReturn(mockResponse);

			mockMvc.perform(post(URL)
					.contentType(MediaType.APPLICATION_JSON)
					.content("""
						{"refreshToken": "valid-refresh-token"}
						"""))
				.andDo(print())
				.andExpect(status().isOk())
				.andExpect(jsonPath("$.accessToken").value("new-access-token"))
				.andExpect(jsonPath("$.refreshToken").value("new-refresh-token"))
				.andExpect(jsonPath("$.expiresIn").value(3600));
		}

		@Test
		@DisplayName("refreshToken 필드 누락 → 400 Bad Request")
		void refresh_refreshToken_누락_400반환() throws Exception {
			mockMvc.perform(post(URL)
					.contentType(MediaType.APPLICATION_JSON)
					.content("{}"))
				.andDo(print())
				.andExpect(status().isBadRequest())
				.andExpect(jsonPath("$.code").value(400));
		}

		@Test
		@DisplayName("만료된 refresh token → 401 Unauthorized")
		void refresh_만료된토큰_401반환() throws Exception {
			given(authService.refresh(any()))
				.willThrow(new BusinessException(ErrorCode.EXPIRED_REFRESH_TOKEN));

			mockMvc.perform(post(URL)
					.contentType(MediaType.APPLICATION_JSON)
					.content("""
						{"refreshToken": "expired-refresh-token"}
						"""))
				.andDo(print())
				.andExpect(status().isUnauthorized())
				.andExpect(jsonPath("$.code").value(401));
		}

		@Test
		@DisplayName("유효하지 않은 refresh token → 401 Unauthorized")
		void refresh_유효하지않은토큰_401반환() throws Exception {
			given(authService.refresh(any()))
				.willThrow(new BusinessException(ErrorCode.INVALID_REFRESH_TOKEN));

			mockMvc.perform(post(URL)
					.contentType(MediaType.APPLICATION_JSON)
					.content("""
						{"refreshToken": "invalid-refresh-token"}
						"""))
				.andDo(print())
				.andExpect(status().isUnauthorized())
				.andExpect(jsonPath("$.code").value(401));
		}
	}
}