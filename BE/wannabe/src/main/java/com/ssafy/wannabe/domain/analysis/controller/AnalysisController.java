package com.ssafy.wannabe.domain.analysis.controller;

import com.ssafy.wannabe.common.response.ApiResponse;
import com.ssafy.wannabe.domain.analysis.dto.request.AiCallbackRequest;
import com.ssafy.wannabe.domain.analysis.dto.response.AnalysisDetailResponse;
import com.ssafy.wannabe.domain.analysis.service.AnalysisService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.Parameter;
import io.swagger.v3.oas.annotations.enums.ParameterIn;
import io.swagger.v3.oas.annotations.media.Content;
import io.swagger.v3.oas.annotations.media.Schema;
import io.swagger.v3.oas.annotations.responses.ApiResponses;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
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

	// ── 분석 상세 조회 ────────────────────────────────────────────────────────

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

	// ── AI 콜백 — 분석 완료 처리 ──────────────────────────────────────────────
	@Operation(
		summary = "분석 결과 저장 (AI 서버 콜백)",
		description = """
			AI 서버가 분석을 완료한 뒤 BE로 결과를 전달하는 내부 콜백 API입니다.
			- `X-API-Key` 헤더로 AI 서버를 인증합니다.
			- `status=SUCCEEDED` 이면 `result_json` 이 필수입니다.
			- `status=FAILED` 이면 `error_message` 를 포함하는 것을 권장합니다.
			"""
	)
	@ApiResponses({
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "200",
			description = "분석 완료 처리 성공"
		),
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "400",
			description = "잘못된 요청 (status=SUCCEEDED 인데 result_json 없음 등)",
			content = @Content(schema = @Schema())
		),
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "401",
			description = "유효하지 않은 API Key",
			content = @Content(schema = @Schema())
		),
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "404",
			description = "분석을 찾을 수 없음",
			content = @Content(schema = @Schema())
		),
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "409",
			description = "이미 완료된 분석",
			content = @Content(schema = @Schema())
		)
	})
	@PostMapping("/{analysis_id}/complete")
	public ResponseEntity<ApiResponse<Void>> completeAnalysis(
		@Parameter(
			name = "X-API-Key",
			description = "AI 서버 인증 키",
			required = true,
			in = ParameterIn.HEADER,
			schema = @Schema(type = "string")
		)
		@RequestHeader("X-API-Key") String apiKey,

		@Parameter(
			name = "analysis_id",
			description = "완료 처리할 분석 고유 ID",
			required = true,
			in = ParameterIn.PATH,
			schema = @Schema(type = "string", format = "uuid")
		)
		@PathVariable("analysis_id") UUID analysisId,

		@Valid @RequestBody AiCallbackRequest request
	) {
		analysisService.completeAnalysis(apiKey, analysisId, request);
		return ResponseEntity.ok(ApiResponse.ok("분석 완료 처리 성공", null));
	}
}