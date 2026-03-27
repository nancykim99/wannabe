package com.ssafy.wannabe.domain.video.controller;

import java.util.UUID;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.ssafy.wannabe.common.exception.BusinessException;
import com.ssafy.wannabe.common.exception.ErrorCode;
import com.ssafy.wannabe.common.response.ApiResponse;
import com.ssafy.wannabe.domain.video.dto.request.VideoMultipartAbortRequest;
import com.ssafy.wannabe.domain.video.dto.request.VideoMultipartCompleteRequest;
import com.ssafy.wannabe.domain.video.dto.request.VideoUploadAiRequest;
import com.ssafy.wannabe.domain.video.dto.request.VideoUploadCompleteRequest;
import com.ssafy.wannabe.domain.video.dto.request.VideoUploadFeRequest;
import com.ssafy.wannabe.domain.video.dto.response.VideoDownloadResponse;
import com.ssafy.wannabe.domain.video.dto.response.VideoMultipartCompleteResponse;
import com.ssafy.wannabe.domain.video.dto.response.VideoUploadCompleteResponse;
import com.ssafy.wannabe.domain.video.dto.response.VideoUploadResponse;
import com.ssafy.wannabe.domain.video.service.VideoService;

import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.Parameter;
import io.swagger.v3.oas.annotations.media.Content;
import io.swagger.v3.oas.annotations.media.ExampleObject;
import io.swagger.v3.oas.annotations.media.Schema;
import io.swagger.v3.oas.annotations.parameters.RequestBody;
import io.swagger.v3.oas.annotations.responses.ApiResponses;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;

@Tag(name = "Video", description = "영상 업로드 및 관리 API")
@Slf4j
@RestController
@RequiredArgsConstructor
@RequestMapping("/videos")
public class VideoController {

	private final VideoService videoService;
	private final ObjectMapper objectMapper;

	@Value("${ai.api-key}")
	private String aiApiKey;

	// ── Multipart 업로드 시작 ─────────────────────────────────────────

	@Operation(
		summary = "Multipart 업로드 시작 (FE/AI 공통)",
		description = """
			Multipart 업로드를 시작하고 파트별 Presigned PUT URL 목록을 반환합니다.
			헤더로 요청 주체를 구분하여 생성 테이블과 버킷이 달라집니다.
			| 요청 주체 | 생성 테이블 | 업로드 버킷 |
			|---|---|---|
			| FE (`X-User-Id`) | `total_analyses` | `total` |
			| AI (`X-AI-Key`) | `sub_analyses` | `sub` |
			"""
	)
	@ApiResponses({
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "200",
			description = "Multipart 업로드 시작 성공"),
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "400",
			description = "잘못된 요청",
			content = @Content(schema = @Schema(hidden = true))),
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "401",
			description = "X-User-Id 또는 X-AI-Key 헤더 누락",
			content = @Content(schema = @Schema(hidden = true))),
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "404",
			description = "유저 / 워너비 / TotalAnalyses 없음",
			content = @Content(schema = @Schema(hidden = true))),
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "500",
			description = "S3 Presigning 중 서버 내부 오류",
			content = @Content(schema = @Schema(hidden = true)))
	})
	@PostMapping("/multipart/start")
	@RequestBody(
		required = true,
		content = @Content(
			mediaType = "application/json",
			schema = @Schema(type = "object"),
			examples = {
				@ExampleObject(
					name = "FE 요청 예시",
					summary = "X-User-Id 헤더와 함께 사용",
					value = """
						{
							"file_name": "my_swing.mp4",
							"analysis_name": "2026년 3월 연습 서브",
							"recorded_at": "2026-03-25T14:30:00",
							"wannabe_id": "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
							"part_count": 5,
							"player_info": { "serve_start_time": 1.23, "player_index": 0 }
						}"""),
				@ExampleObject(
					name = "AI 요청 예시",
					summary = "X-AI-Key 헤더와 함께 사용",
					value = """
						{
							"file_name": "best1_shot.mp4",
							"total_analysis_id": "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb",
							"part_count": 3
						}""")
			}
		)
	)
	public ResponseEntity<ApiResponse<VideoUploadResponse>> startMultipartUpload(
		@Parameter(
			description = "사용자 UUID (FE 요청 시)",
			in = io.swagger.v3.oas.annotations.enums.ParameterIn.HEADER)
		@RequestHeader(value = "X-User-Id", required = false) UUID userId,
		@Parameter(
			description = "AI 서버 API Key (AI 요청 시)",
			in = io.swagger.v3.oas.annotations.enums.ParameterIn.HEADER)
		@RequestHeader(value = "X-AI-Key", required = false) String aiKey,
		@org.springframework.web.bind.annotation.RequestBody JsonNode body
	) {
		if (userId != null) {
			VideoUploadFeRequest request = objectMapper.convertValue(body, VideoUploadFeRequest.class);
			log.info("[multipart-start] received - thread={}, fileName={}, time={}",
				Thread.currentThread().getName(),
				request.fileName(),
				System.currentTimeMillis()
			);
			return ResponseEntity.ok(ApiResponse.ok("Multipart 업로드가 시작되었습니다.",
				videoService.startFeMultipartUpload(userId, request)));
		}

		if (aiKey != null) {
			VideoUploadAiRequest request = objectMapper.convertValue(body, VideoUploadAiRequest.class);
			log.info("[multipart-start] received - thread={}, fileName={}, time={}",
				Thread.currentThread().getName(),
				request.fileName(),
				System.currentTimeMillis()
			);
			return ResponseEntity.ok(ApiResponse.ok("Multipart 업로드가 시작되었습니다.",
				videoService.startAiMultipartUpload(request)));
		}

		throw new BusinessException(ErrorCode.UNAUTHORIZED);
	}

	// ── Multipart 업로드 완료 ─────────────────────────────────────────

	@Operation(
		summary = "Multipart 업로드 완료 (FE/AI 공통)",
		description = "모든 파트 업로드 완료 후 MinIO에 파일 합치기를 요청합니다."
	)
	@ApiResponses({
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "200",
			description = "Multipart 업로드 완료 성공"),
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "400",
			description = "잘못된 요청",
			content = @Content(schema = @Schema(hidden = true))),
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "401",
			description = "헤더 누락",
			content = @Content(schema = @Schema(hidden = true))),
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "500",
			description = "S3 완료 처리 중 오류",
			content = @Content(schema = @Schema(hidden = true)))
	})
	@PostMapping("/multipart/complete")
	public ResponseEntity<ApiResponse<VideoMultipartCompleteResponse>> completeMultipartUpload(
		@Parameter(
			description = "사용자 UUID (FE 요청 시)",
			in = io.swagger.v3.oas.annotations.enums.ParameterIn.HEADER)
		@RequestHeader(value = "X-User-Id", required = false) UUID userId,
		@Parameter(
			description = "AI 서버 API Key (AI 요청 시)",
			in = io.swagger.v3.oas.annotations.enums.ParameterIn.HEADER)
		@RequestHeader(value = "X-AI-Key", required = false) String aiKey,
		@Valid @org.springframework.web.bind.annotation.RequestBody VideoMultipartCompleteRequest request
	) {
		if (userId == null && aiKey == null) {
			throw new BusinessException(ErrorCode.UNAUTHORIZED);
		}
		if (aiKey != null && !aiApiKey.equals(aiKey)) {
			throw new BusinessException(ErrorCode.INVALID_API_KEY);
		}

		return ResponseEntity.ok(ApiResponse.ok("Multipart 업로드가 완료되었습니다.",
			videoService.completeMultipartUpload(request)));
	}

	// ── Multipart 업로드 중단 ─────────────────────────────────────────

	@Operation(
		summary = "Multipart 업로드 중단 (FE/AI 공통)",
		description = """
			사용자가 업로드를 강제 중단할 때 호출합니다.
			MinIO 임시 파트를 즉시 정리하고 DB status를 CANCELLED로 변경합니다."""
	)
	@ApiResponses({
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "200",
			description = "Multipart 업로드 중단 성공"),
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "400",
			description = "잘못된 요청",
			content = @Content(schema = @Schema(hidden = true))),
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "401",
			description = "헤더 누락",
			content = @Content(schema = @Schema(hidden = true))),
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "404",
			description = "s3Key로 레코드 조회 실패",
			content = @Content(schema = @Schema(hidden = true))),
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "500",
			description = "S3 중단 처리 중 오류",
			content = @Content(schema = @Schema(hidden = true)))
	})
	@PostMapping("/multipart/abort")
	public ResponseEntity<ApiResponse<Void>> abortMultipartUpload(
		@Parameter(
			description = "사용자 UUID (FE 요청 시)",
			in = io.swagger.v3.oas.annotations.enums.ParameterIn.HEADER)
		@RequestHeader(value = "X-User-Id", required = false) UUID userId,
		@Parameter(
			description = "AI 서버 API Key (AI 요청 시)",
			in = io.swagger.v3.oas.annotations.enums.ParameterIn.HEADER)
		@RequestHeader(value = "X-AI-Key", required = false) String aiKey,
		@Valid @org.springframework.web.bind.annotation.RequestBody VideoMultipartAbortRequest request
	) {
		if (userId == null && aiKey == null) {
			throw new BusinessException(ErrorCode.UNAUTHORIZED);
		}
		if (aiKey != null && !aiApiKey.equals(aiKey)) {
			throw new BusinessException(ErrorCode.INVALID_API_KEY);
		}

		videoService.abortMultipartUpload(request);
		return ResponseEntity.ok(ApiResponse.ok("Multipart 업로드가 중단되었습니다.", null));
	}

	// ── 다운로드 Presigned URL ────────────────────────────────────────

	@Operation(
		summary = "MinIO Presigned URL 발급 (영상 다운로드용)",
		description = """
			영상 다운로드를 위한 Presigned GET URL을 발급합니다.
			| 요청 주체 | 조회 테이블 | 다운로드 버킷 |
			|---|---|---|
			| USER (`X-User-Id`) | `sub_analyses` (BEST1) | `sub` |
			| AI (`X-AI-Key`) | `total_analyses` | `total` |
			- 두 헤더 모두 없거나 모두 존재하면 400을 반환합니다.
			- 유효 기간: 3600초
			"""
	)
	@ApiResponses({
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "200",
			description = "Presigned URL 발급 성공",
			content = @Content(schema = @Schema(implementation = VideoDownloadResponse.class))),
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "400",
			description = "헤더 누락 또는 중복",
			content = @Content(schema = @Schema(hidden = true))),
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "404",
			description = "영상을 찾을 수 없음",
			content = @Content(schema = @Schema(hidden = true))),
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "500",
			description = "S3 Presigning 중 서버 내부 오류 발생",
			content = @Content(schema = @Schema(hidden = true)))
	})
	@GetMapping("/{videoId}/download")
	public ResponseEntity<ApiResponse<VideoDownloadResponse>> getDownloadPresignedUrl(
		@Parameter(
			description = "사용자 UUID (USER 요청 시)",
			in = io.swagger.v3.oas.annotations.enums.ParameterIn.HEADER)
		@RequestHeader(value = "X-User-Id", required = false) UUID userId,
		@Parameter(
			description = "AI 서버 API Key (AI 요청 시)",
			in = io.swagger.v3.oas.annotations.enums.ParameterIn.HEADER)
		@RequestHeader(value = "X-AI-Key", required = false) String aiKey,
		@Parameter(
			description = "다운로드할 영상의 UUID",
			example = "550e8400-e29b-41d4-a716-446655440000")
		@PathVariable UUID videoId
	) {
		if ((userId == null) == (aiKey == null)) {
			throw new BusinessException(ErrorCode.INVALID_INPUT);
		}

		VideoDownloadResponse response = videoService.getDownloadPresignedUrl(videoId, userId, aiKey);
		return ResponseEntity.ok(ApiResponse.ok("다운로드 URL이 발급되었습니다.", response));
	}

	// ── 업로드 완료 통보 (FE / AI 공통) ──────────────────────────────

	@Operation(
		summary = "영상 업로드 완료 통보 (FE / AI 공통)",
		description = """
			Multipart complete 후 BE에 완료를 통보합니다.
			AI 분석 시작을 동기 호출하여 status를 PROCESSING으로 전이합니다.
			| 요청 주체 | 인증 헤더 | `upload_type` | 조회 테이블 | AI 호출 |
			|---|---|---|---|---|
			| FE | `X-User-Id` | `TOTAL` | `total_analyses` | `POST /analyses/total/start` |
			| AI | `X-AI-Key`  | `SUB`   | `sub_analyses`   | `POST /analyses/sub/{id}/start` |
			"""
	)
	@ApiResponses({
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "200",
			description = "분석 요청 완료 (status: PROCESSING)",
			content = @Content(schema = @Schema(implementation = VideoUploadCompleteResponse.class))),
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "400",
			description = "upload_type 값이 TOTAL / SUB 이외",
			content = @Content(schema = @Schema(hidden = true))),
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "401",
			description = "X-User-Id / X-AI-Key 누락 또는 AI Key 불일치",
			content = @Content(schema = @Schema(hidden = true))),
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "404",
			description = "s3_key 로 레코드 조회 실패 또는 MinIO 파일 미존재",
			content = @Content(schema = @Schema(hidden = true))),
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "409",
			description = "이미 PROCESSING 이상 상태 (중복 요청)",
			content = @Content(schema = @Schema(hidden = true))),
		@io.swagger.v3.oas.annotations.responses.ApiResponse(
			responseCode = "502",
			description = "AI 서버 동기 호출 실패",
			content = @Content(schema = @Schema(hidden = true)))
	})
	@PostMapping("/upload-complete")
	public ResponseEntity<ApiResponse<VideoUploadCompleteResponse>> notifyUploadComplete(
		@Parameter(
			name = "X-User-Id",
			description = "사용자 UUID (FE 요청 시)",
			in = io.swagger.v3.oas.annotations.enums.ParameterIn.HEADER,
			schema = @Schema(type = "string", format = "uuid"))
		@RequestHeader(value = "X-User-Id", required = false) UUID userId,
		@Parameter(
			name = "X-AI-Key",
			description = "AI 서버 API Key (AI 요청 시)",
			in = io.swagger.v3.oas.annotations.enums.ParameterIn.HEADER,
			schema = @Schema(type = "string"))
		@RequestHeader(value = "X-AI-Key", required = false) String aiKey,
		@Valid @org.springframework.web.bind.annotation.RequestBody VideoUploadCompleteRequest request
	) {
		if (userId == null && aiKey == null) {
			throw new BusinessException(ErrorCode.UNAUTHORIZED);
		}
		if (aiKey != null && !aiApiKey.equals(aiKey)) {
			throw new BusinessException(ErrorCode.INVALID_API_KEY);
		}

		VideoUploadCompleteResponse response = videoService.notifyUploadComplete(userId, request);
		return ResponseEntity.ok(ApiResponse.ok("분석 요청이 완료되었습니다.", response));
	}
}
