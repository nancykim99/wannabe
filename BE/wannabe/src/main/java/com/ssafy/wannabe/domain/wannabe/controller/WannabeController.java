package com.ssafy.wannabe.domain.wannabe.controller;

import java.util.List;
import java.util.UUID;

import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import com.ssafy.wannabe.common.exception.BusinessException;
import com.ssafy.wannabe.common.exception.ErrorCode;
import com.ssafy.wannabe.common.response.ApiResponse;
import com.ssafy.wannabe.domain.wannabe.dto.response.WannabeListItemResponse;
import com.ssafy.wannabe.domain.wannabe.service.WannabeService;

import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.Parameter;
import io.swagger.v3.oas.annotations.enums.ParameterIn;
import io.swagger.v3.oas.annotations.media.Content;
import io.swagger.v3.oas.annotations.media.Schema;
import io.swagger.v3.oas.annotations.responses.ApiResponses;
import io.swagger.v3.oas.annotations.tags.Tag;
import lombok.RequiredArgsConstructor;

@Tag(name = "Wannabe", description = "워너비 API")
@RestController
@RequiredArgsConstructor
@RequestMapping("/wannabes")
public class WannabeController {

	private final WannabeService wannabeService;

	@Operation(
		summary = "워너비 목록 조회",
		description = "선수 선택 화면에서 사용할 워너비 목록을 조회합니다."
	)
	@ApiResponses({
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "200",
			description = "워너비 목록 조회 성공"),
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "400",
			description = "잘못된 요청 (X-User-Id 누락 또는 형식 오류)",
			content = @Content(schema = @Schema(hidden = true))),
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "404",
			description = "요청 유저를 찾을 수 없음",
			content = @Content(schema = @Schema(hidden = true)))
	})
	@GetMapping
	public ResponseEntity<ApiResponse<List<WannabeListItemResponse>>> getWannabes(
		@Parameter(
			name = "X-User-Id",
			description = "요청 사용자 UUID",
			required = true,
			in = ParameterIn.HEADER,
			schema = @Schema(
				type = "string",
				format = "uuid",
				example = "3fa85f64-5717-4562-b3fc-2c963f66afa6"
			)
		)
		@RequestHeader("X-User-Id") String xUserId
	) {
		UUID userId = parseUserId(xUserId);
		List<WannabeListItemResponse> response = wannabeService.getWannabes(userId);
		return ResponseEntity.ok(ApiResponse.ok("워너비 목록 조회 성공", response));
	}

	private UUID parseUserId(String xUserId) {
		try {
			return UUID.fromString(xUserId);
		} catch (IllegalArgumentException e) {
			throw new BusinessException(ErrorCode.INVALID_INPUT);
		}
	}
}
