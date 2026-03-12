package com.ssafy.wannabe.domain.analysis.controller;

import com.ssafy.wannabe.common.response.ApiResponse;
import com.ssafy.wannabe.domain.analysis.dto.response.SubAnalysisDetailResponse;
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

	// ── 클립 분석 상세 조회 ───────────────────────────────────────────────────

	@Operation(
		summary = "클립 분석 상세 조회",
		description = "클립 목록에서 항목 하나를 클릭했을 때 호출합니다. sub_analyses 테이블에서 id 로 단건 조회하여 모든 컬럼을 반환합니다."
	)
	@ApiResponses({
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "200",
			description = "클립 분석 상세 조회 성공"
		),
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "403",
			description = "해당 클립 분석에 접근 권한 없음",
			content = @Content(schema = @Schema())
		),
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "404",
			description = "클립 분석을 찾을 수 없음",
			content = @Content(schema = @Schema())
		)
	})
	@GetMapping("/sub-analyses/{sub_analysis_id}")
	public ResponseEntity<ApiResponse<SubAnalysisDetailResponse>> getSubAnalysisDetail(
		@Parameter(
			name = "X-User-Id",
			description = "요청 사용자 ID",
			required = true,
			in = ParameterIn.HEADER,
			schema = @Schema(type = "string", format = "uuid")
		)
		@RequestHeader("X-User-Id") UUID xUserId,

		@Parameter(
			name = "sub_analysis_id",
			description = "클립 분석 고유 ID (sub_analyses.id)",
			required = true,
			in = ParameterIn.PATH,
			schema = @Schema(type = "string", format = "uuid")
		)
		@PathVariable("sub_analysis_id") UUID subAnalysisId
	) {
		SubAnalysisDetailResponse response = analysisService.getSubAnalysisDetail(xUserId, subAnalysisId);
		return ResponseEntity.ok(ApiResponse.ok("클립 분석 상세 조회 성공", response));
	}
}