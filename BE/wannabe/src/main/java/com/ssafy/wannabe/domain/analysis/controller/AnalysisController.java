package com.ssafy.wannabe.domain.analysis.controller;

import java.util.UUID;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import com.ssafy.wannabe.common.exception.BusinessException;
import com.ssafy.wannabe.common.exception.ErrorCode;
import com.ssafy.wannabe.common.response.ApiResponse;
import com.ssafy.wannabe.domain.analysis.dto.request.SubAnalysisCompleteRequest;
import com.ssafy.wannabe.domain.analysis.dto.request.TotalAnalysisCompleteRequest;
import com.ssafy.wannabe.domain.analysis.dto.response.SubAnalysisDetailResponse;
import com.ssafy.wannabe.domain.analysis.dto.response.SubAnalysisListResponse;
import com.ssafy.wannabe.domain.analysis.dto.response.TotalAnalysisListResponse;
import com.ssafy.wannabe.domain.analysis.entity.enums.AnalysisStatus;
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

@Tag(name = "Analysis", description = "분석 API")
@RestController
@RequiredArgsConstructor
@RequestMapping("/analyses")
public class AnalysisController {

	private final AnalysisService analysisService;

	@Value("${ai.api-key}")
	private String aiApiKey;

	@Operation(
		summary = "전체 분석 목록 조회",
		description = """
			total_analyses 테이블에서 user_id 기준 분석 목록을 조회합니다.
			- page 기본값: 0
			- size 기본값: 20
			- status 허용값: PROCESSING | SUCCEEDED | FAILED
			- 정렬: created_at DESC
			"""
	)
	@ApiResponses({
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "200",
			description = "분석 목록 조회 성공"),
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "400",
			description = "잘못된 요청 (X-User-Id 형식 오류, page/size 오류, status 허용값 오류)",
			content = @Content(schema = @Schema()))
	})
	@GetMapping
	public ResponseEntity<ApiResponse<TotalAnalysisListResponse>> getTotalAnalyses(
		@Parameter(
			name = "X-User-Id",
			description = "요청 사용자 UUID",
			required = true,
			in = ParameterIn.HEADER,
			schema = @Schema(type = "string", format = "uuid")
		)
		@RequestHeader("X-User-Id") String xUserId,
		@Parameter(
			name = "page",
			description = "페이지 번호 (0-base)",
			in = ParameterIn.QUERY,
			schema = @Schema(type = "integer", defaultValue = "0", minimum = "0")
		)
		@RequestParam(name = "page", defaultValue = "0") int page,
		@Parameter(
			name = "size",
			description = "페이지 크기",
			in = ParameterIn.QUERY,
			schema = @Schema(type = "integer", defaultValue = "20", minimum = "1")
		)
		@RequestParam(name = "size", defaultValue = "20") int size,
		@Parameter(
			name = "status",
			description = "상태 필터",
			in = ParameterIn.QUERY,
			schema = @Schema(
				type = "string",
				allowableValues = {"PROCESSING", "SUCCEEDED", "FAILED"}
			)
		)
		@RequestParam(name = "status", required = false) String status
	) {
		UUID requestUserId = parseUserId(xUserId);
		AnalysisStatus parsedStatus = parseListStatus(status);

		TotalAnalysisListResponse response = analysisService.getTotalAnalyses(
			requestUserId,
			page,
			size,
			parsedStatus
		);

		return ResponseEntity.ok(ApiResponse.ok("분석 목록 조회 성공", response));
	}

	// ── 클립 목록 조회 (BEST/WORST) ────────────────────────────────────────
	@Operation(
		summary = "클립 목록 조회 (BEST/WORST)",
		description = """
			total_analysis_id에 속한 sub_analyses 중 BEST1/2/3, WORST1/2/3만 조회합니다.
			NORMAL 타입은 제외됩니다.
			"""
	)
	@ApiResponses({
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "200",
			description = "클립 목록 조회 성공"),
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "403",
			description = "해당 분석에 접근 권한 없음",
			content = @Content(schema = @Schema())),
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "404",
			description = "전체 분석을 찾을 수 없음",
			content = @Content(schema = @Schema()))
	})
	@GetMapping("/{total_analysis_id}/sub-analyses")
	public ResponseEntity<ApiResponse<SubAnalysisListResponse>> getSubAnalysesList(
		@Parameter(
			name = "X-User-Id",
			description = "요청 사용자 ID",
			required = true,
			in = ParameterIn.HEADER,
			schema = @Schema(type = "string", format = "uuid")
		)
		@RequestHeader("X-User-Id") UUID xUserId,

		@Parameter(
			name = "total_analysis_id",
			description = "전체 분석 고유 ID (total_analyses.id)",
			required = true,
			in = ParameterIn.PATH,
			schema = @Schema(type = "string", format = "uuid")
		)
		@PathVariable("total_analysis_id") UUID totalAnalysisId
	) {
		SubAnalysisListResponse response = analysisService.getSubAnalysesList(xUserId, totalAnalysisId);
		return ResponseEntity.ok(ApiResponse.ok("클립 목록 조회 성공", response));
	}

	// ── 클립 분석 상세 조회 ───────────────────────────────────────────────────

	@Operation(
		summary = "클립 분석 상세 조회",
		description = "클립 목록에서 항목 하나를 클릭했을 때 호출합니다."
			+ " sub_analyses 테이블에서 id 로 단건 조회하여 모든 컬럼을 반환합니다."
	)
	@ApiResponses({
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "200",
			description = "클립 분석 상세 조회 성공"),
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "403",
			description = "해당 클립 분석에 접근 권한 없음",
			content = @Content(schema = @Schema())),
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "404",
			description = "클립 분석을 찾을 수 없음",
			content = @Content(schema = @Schema()))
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

	// ── 클립 분석 완료 통보 (AI 서버 콜백) ────────────────────────────────────

	@Operation(
		summary = "클립 분석 완료 통보 (AI 서버 전용)",
		description = """
			AI 서버가 클립 분석을 마친 뒤 결과를 BE 에 저장 요청합니다.
			**처리 순서**
			1. X-AI-Key 헤더로 AI 서버 인증
			2. `sub_analyses.status` → `SUCCEEDED` / `FAILED` 로 전이
			3. SUCCEEDED 시: result_json 저장 (필수)
			"""
	)
	@ApiResponses({
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "200",
			description = "클립 분석 결과가 저장되었습니다."),
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "400",
			description = "잘못된 요청 (status 누락 또는 result_json 누락)",
			content = @Content(schema = @Schema())),
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "401",
			description = "X-AI-Key 누락 또는 인증 실패",
			content = @Content(schema = @Schema())),
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "404",
			description = "클립 분석을 찾을 수 없음",
			content = @Content(schema = @Schema())),
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "409",
			description = "이미 완료된 클립 분석 또는 잘못된 상태",
			content = @Content(schema = @Schema()))
	})
	@PostMapping("/sub/{sub_analysis_id}/complete")
	public ResponseEntity<ApiResponse<Void>> completeSubAnalysis(
		@Parameter(
			name = "X-AI-Key",
			description = "AI 서버 인증 키",
			required = true,
			in = ParameterIn.HEADER,
			schema = @Schema(type = "string")
		)
		@RequestHeader("X-AI-Key") String xAiKey,

		@Parameter(
			name = "sub_analysis_id",
			description = "클립 분석 고유 ID (sub_analyses.id)",
			required = true,
			in = ParameterIn.PATH,
			schema = @Schema(type = "string", format = "uuid")
		)
		@PathVariable("sub_analysis_id") UUID subAnalysisId,

		@Valid @RequestBody SubAnalysisCompleteRequest request
	) {
		if (!aiApiKey.equals(xAiKey)) {
			throw new BusinessException(ErrorCode.INVALID_API_KEY);
		}

		analysisService.completeSubAnalysis(subAnalysisId, request);
		return ResponseEntity.ok(ApiResponse.ok("클립 분석 결과가 저장되었습니다.", null));
	}

	// ── 전체 분석 완료 통보 (AI 서버 콜백) ────────────────────────────────────

	@Operation(
		summary = "전체 분석 완료 통보 (AI 서버 전용)",
		description = """
			AI 서버가 모든 클립 분석을 마친 뒤 전체 분석 완료를 BE 에 통보합니다.
			**처리 순서**
			1. X-AI-Key 헤더로 AI 서버 인증
			2. `total_analyses.status` → `SUCCEEDED` / `FAILED` 로 전이
			3. SUCCEEDED 시: MinIO `total` 버킷에서 원본 영상 삭제 (실패해도 완료 처리는 유지)
			"""
	)
	@ApiResponses({
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "200",
			description = "분석 완료 처리 성공"),
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "400",
			description = "잘못된 요청 (status 누락 등)",
			content = @Content(schema = @Schema())),
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "401",
			description = "X-AI-Key 누락 또는 인증 실패",
			content = @Content(schema = @Schema())),
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "404",
			description = "전체 분석을 찾을 수 없음",
			content = @Content(schema = @Schema())),
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "409",
			description = "이미 완료된 분석 (SUCCEEDED / FAILED)",
			content = @Content(schema = @Schema()))
	})
	@PostMapping("/total/{total_analysis_id}/complete")
	public ResponseEntity<ApiResponse<Void>> completeTotalAnalysis(
		@Parameter(
			name = "X-AI-Key",
			description = "AI 서버 인증 키",
			required = true,
			in = ParameterIn.HEADER,
			schema = @Schema(type = "string")
		)
		@RequestHeader("X-AI-Key") String xAiKey,

		@Parameter(
			name = "total_analysis_id",
			description = "전체 분석 고유 ID (total_analyses.id)",
			required = true,
			in = ParameterIn.PATH,
			schema = @Schema(type = "string", format = "uuid")
		)
		@PathVariable("total_analysis_id") UUID totalAnalysisId,

		@Valid @RequestBody TotalAnalysisCompleteRequest request
	) {
		if (!aiApiKey.equals(xAiKey)) {
			throw new BusinessException(ErrorCode.INVALID_API_KEY);
		}

		analysisService.completeTotalAnalysis(totalAnalysisId, request);
		return ResponseEntity.ok(ApiResponse.ok("분석 완료 처리 성공", null));
	}

	private UUID parseUserId(String xUserId) {
		try {
			return UUID.fromString(xUserId);
		} catch (IllegalArgumentException ex) {
			throw new BusinessException(ErrorCode.INVALID_INPUT);
		}
	}

	private AnalysisStatus parseListStatus(String status) {
		if (status == null) {
			return null;
		}

		try {
			AnalysisStatus parsed = AnalysisStatus.valueOf(status);
			if (parsed != AnalysisStatus.PROCESSING
				&& parsed != AnalysisStatus.SUCCEEDED
				&& parsed != AnalysisStatus.FAILED) {
				throw new BusinessException(ErrorCode.INVALID_INPUT);
			}
			return parsed;
		} catch (IllegalArgumentException ex) {
			throw new BusinessException(ErrorCode.INVALID_INPUT);
		}
	}
}
