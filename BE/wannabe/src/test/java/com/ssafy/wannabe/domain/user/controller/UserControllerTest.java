package com.ssafy.wannabe.domain.user.controller;

import static org.mockito.ArgumentMatchers.*;
import static org.mockito.BDDMockito.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultHandlers.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

import java.time.LocalDateTime;
import java.util.UUID;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.boot.test.mock.mockito.MockBean;
import org.springframework.data.jpa.mapping.JpaMetamodelMappingContext;
import org.springframework.security.test.context.support.WithMockUser;
import org.springframework.test.web.servlet.MockMvc;

import com.ssafy.wannabe.common.exception.BusinessException;
import com.ssafy.wannabe.common.exception.ErrorCode;
import com.ssafy.wannabe.common.jwt.JwtService;
import com.ssafy.wannabe.domain.user.dto.response.UserMeResponse;
import com.ssafy.wannabe.domain.user.entity.enums.OAuthProvider;
import com.ssafy.wannabe.domain.user.entity.enums.Role;
import com.ssafy.wannabe.domain.user.service.UserService;

@WebMvcTest(UserController.class)
@MockBean(JpaMetamodelMappingContext.class)
@DisplayName("UserController 슬라이스 테스트")
class UserControllerTest {

	@Autowired
	private MockMvc mockMvc;

	@MockBean
	private JwtService jwtService;

	@MockBean
	private UserService userService;

	private static final UUID USER_ID = UUID.fromString("aaaaaaaa-0000-0000-0000-000000000001");

	private UserMeResponse makeResponse() {
		return new UserMeResponse(
			USER_ID,
			"test@example.com",
			"테스트유저",
			OAuthProvider.GOOGLE,
			Role.USER,
			LocalDateTime.of(2024, 1, 1, 0, 0, 0)
		);
	}

	// ════════════════════════════════════════════════════════════════════════
	// GET /users/me — 내 정보 조회
	// ════════════════════════════════════════════════════════════════════════

	@Nested
	@DisplayName("내 정보 조회")
	class GetMe {

		private static final String URL = "/users/me";

		@Test
		@WithMockUser
		@DisplayName("정상 요청 → 200 OK, 응답 필드 검증")
		void getMe_정상_200반환() throws Exception {
			given(userService.getMe(USER_ID)).willReturn(makeResponse());

			mockMvc.perform(get(URL)
					.header("X-User-Id", USER_ID.toString()))
				.andDo(print())
				.andExpect(status().isOk())
				.andExpect(jsonPath("$.id").value(USER_ID.toString()))
				.andExpect(jsonPath("$.email").value("test@example.com"))
				.andExpect(jsonPath("$.nickname").value("테스트유저"))
				.andExpect(jsonPath("$.provider").value("GOOGLE"))
				.andExpect(jsonPath("$.role").value("USER"))
				.andExpect(jsonPath("$.createdAt").exists());
		}

		@Test
		@WithMockUser
		@DisplayName("X-User-Id 헤더 누락 → 400 Bad Request")
		void getMe_헤더누락_400반환() throws Exception {
			mockMvc.perform(get(URL))
				.andDo(print())
				.andExpect(status().isBadRequest())
				.andExpect(jsonPath("$.code").value(400));
		}

		@Test
		@WithMockUser
		@DisplayName("존재하지 않는 userId → 404 Not Found")
		void getMe_존재하지않는유저_404반환() throws Exception {
			given(userService.getMe(USER_ID))
				.willThrow(new BusinessException(ErrorCode.USER_NOT_FOUND));

			mockMvc.perform(get(URL)
					.header("X-User-Id", USER_ID.toString()))
				.andDo(print())
				.andExpect(status().isNotFound())
				.andExpect(jsonPath("$.code").value(404));
		}
	}
}
