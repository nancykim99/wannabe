package com.ssafy.wannabe.domain.analysis.controller;

import com.ssafy.wannabe.common.response.ApiResponse;
import com.ssafy.wannabe.domain.analysis.dto.response.AnalysisDetailResponse;
import com.ssafy.wannabe.domain.analysis.service.AnalysisService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.Parameter;
import io.swagger.v3.oas.annotations.enums.ParameterIn;
import io.swagger.v3.oas.annotations.media.Content;
import io.swagger.v3.oas.annotations.media.Schema;
import io.swagger.v3.oas.annotations.responses.ApiResponses;
import io.swagger.v3.oas.annotations.tags.Tag;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.UUID;

@Tag(name = "Analysis", description = "분석 API")
@RestController
@RequiredArgsConstructor
@RequestMapping("/analyses")
public class AnalysisController {

	private final AnalysisService analysisService;

	@Operation(
		summary = "분석 상세 조회",
		description = "특정 분석의 전체 정보를 조회합니다."
	)
	@ApiResponses({
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "200",
			description = "조회 성공"
			// content 미지정 → springdoc이 실제 반환 타입
			// ResponseEntity<ApiResponse<AnalysisDetailResponse>> 를 그대로 추론
		),
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "403",
			description = "접근 권한 없음",
			content = @Content(schema = @Schema())
		),
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "404",
			description = "분석을 찾을 수 없음",
			content = @Content(schema = @Schema())
		)
	})
	@GetMapping("/{analysis_id}")
	public ResponseEntity<ApiResponse<AnalysisDetailResponse>> getAnalysisDetail(
		@Parameter(
			name = "X-User-Id",
			description = "요청 사용자 ID",
			required = true,
			in = ParameterIn.HEADER,
			schema = @Schema(type = "string", format = "uuid")
		)
		@RequestHeader("X-User-Id") UUID xUserId,

		@Parameter(
			name = "analysis_id",
			description = "분석 고유 ID",
			required = true,
			in = ParameterIn.PATH,
			schema = @Schema(type = "string", format = "uuid")
		)
		@PathVariable("analysis_id") UUID analysisId
	) {
		AnalysisDetailResponse response = analysisService.getAnalysisDetail(xUserId, analysisId);
		return ResponseEntity.ok(ApiResponse.ok("분석 상세 조회 성공", response));
	}
}