package com.ssafy.wannabe.domain.wannabe.controller;

import static org.mockito.ArgumentMatchers.*;
import static org.mockito.BDDMockito.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultHandlers.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

import java.util.List;
import java.util.UUID;

import org.junit.jupiter.api.DisplayName;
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
import com.ssafy.wannabe.domain.wannabe.dto.response.WannabeListItemResponse;
import com.ssafy.wannabe.domain.wannabe.service.WannabeService;

@WebMvcTest(WannabeController.class)
@MockBean(JpaMetamodelMappingContext.class)
@DisplayName("WannabeController 단위 테스트")
class WannabeControllerTest {

	@Autowired
	private MockMvc mockMvc;

	@MockBean
	private JwtService jwtService;

	@MockBean
	private WannabeService wannabeService;

	private static final String URL = "/wannabes";
	private static final UUID USER_ID = UUID.fromString("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa");
	private static final UUID WANNABE_ID_1 = UUID.fromString("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb");
	private static final UUID WANNABE_ID_2 = UUID.fromString("cccccccc-cccc-cccc-cccc-cccccccccccc");

	@Test
	@WithMockUser
	@DisplayName("유효한 X-User-Id 헤더로 요청하면 워너비 목록을 반환한다")
	void getWannabes_success() throws Exception {
		List<WannabeListItemResponse> response = List.of(
			new WannabeListItemResponse(
				WANNABE_ID_1,
				"Carlos Alcaraz",
				"MALE",
				"RIGHT",
				"https://cdn.wannabe.com/players/alcaraz.jpg"
			),
			new WannabeListItemResponse(
				WANNABE_ID_2,
				"Roger Federer",
				"MALE",
				"RIGHT",
				"https://cdn.wannabe.com/players/federer.jpg"
			)
		);

		given(wannabeService.getWannabes(USER_ID)).willReturn(response);

		mockMvc.perform(get(URL).header("X-User-Id", USER_ID.toString()))
			.andDo(print())
			.andExpect(status().isOk())
			.andExpect(jsonPath("$.code").value(200))
			.andExpect(jsonPath("$.message").value("워너비 목록 조회 성공"))
			.andExpect(jsonPath("$.data.length()").value(2))
			.andExpect(jsonPath("$.data[0].wannabe_id").value(WANNABE_ID_1.toString()))
			.andExpect(jsonPath("$.data[0].name").value("Carlos Alcaraz"))
			.andExpect(jsonPath("$.data[0].gender").value("MALE"))
			.andExpect(jsonPath("$.data[0].handedness").value("RIGHT"))
			.andExpect(jsonPath("$.data[0].profile_image_url").value("https://cdn.wannabe.com/players/alcaraz.jpg"));
	}

	@Test
	@WithMockUser
	@DisplayName("X-User-Id 헤더가 없으면 400을 반환한다")
	void getWannabes_missingHeader() throws Exception {
		mockMvc.perform(get(URL))
			.andDo(print())
			.andExpect(status().isBadRequest())
			.andExpect(jsonPath("$.code").value(400));

		verify(wannabeService, never()).getWannabes(any());
	}

	@Test
	@WithMockUser
	@DisplayName("X-User-Id가 UUID 형식이 아니면 400을 반환한다")
	void getWannabes_invalidHeader() throws Exception {
		mockMvc.perform(get(URL).header("X-User-Id", "not-a-uuid"))
			.andDo(print())
			.andExpect(status().isBadRequest())
			.andExpect(jsonPath("$.code").value(400));

		verify(wannabeService, never()).getWannabes(any());
	}

	@Test
	@WithMockUser
	@DisplayName("요청 유저가 없으면 404를 반환한다")
	void getWannabes_userNotFound() throws Exception {
		given(wannabeService.getWannabes(USER_ID))
			.willThrow(new BusinessException(ErrorCode.USER_NOT_FOUND));

		mockMvc.perform(get(URL).header("X-User-Id", USER_ID.toString()))
			.andDo(print())
			.andExpect(status().isNotFound())
			.andExpect(jsonPath("$.code").value(404));
	}
}
