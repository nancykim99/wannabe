package com.ssafy.wannabe.domain.video.controller;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.ssafy.wannabe.common.exception.BusinessException;
import com.ssafy.wannabe.common.exception.ErrorCode;
import com.ssafy.wannabe.common.response.ApiResponse;
import com.ssafy.wannabe.domain.video.dto.request.VideoUploadAiRequest;
import com.ssafy.wannabe.domain.video.dto.request.VideoUploadFeRequest;
import com.ssafy.wannabe.domain.video.dto.response.VideoDownloadResponse;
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
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.UUID;

@Tag(name = "Video", description = "영상 업로드 및 관리 API")
@RestController
@RequiredArgsConstructor
@RequestMapping("/videos")
public class VideoController {

    private final VideoService videoService;
    private final ObjectMapper objectMapper;

    @Operation(
            summary = "MinIO Presigned URL 발급 (FE/AI 영상 업로드용)",
            description = """
                    FE와 AI가 공통으로 사용하는 업로드 Presigned URL 발급 API.
                    헤더로 요청 주체를 구분하여 생성 테이블과 버킷이 달라진다.

                    | 요청 주체 | 생성 테이블 | 업로드 버킷 |
                    |---|---|---|
                    | FE (`X-User-Id`) | `total_analyses` | `total` |
                    | AI (`X-AI-Key`) | `sub_analyses` | `sub` |
                    """
    )
    @ApiResponses({
            @io.swagger.v3.oas.annotations.responses.ApiResponse(
                    responseCode = "200",
                    description = "Presigned URL 발급 성공"
            ),
            @io.swagger.v3.oas.annotations.responses.ApiResponse(
                    responseCode = "400",
                    description = "잘못된 요청",
                    content = @Content(schema = @Schema(hidden = true))
            ),
            @io.swagger.v3.oas.annotations.responses.ApiResponse(
                    responseCode = "401",
                    description = "X-User-Id 또는 X-AI-Key 헤더 누락",
                    content = @Content(schema = @Schema(hidden = true))
            ),
            @io.swagger.v3.oas.annotations.responses.ApiResponse(
                    responseCode = "404",
                    description = "유저 / 워너비 / TotalAnalyses 없음",
                    content = @Content(schema = @Schema(hidden = true))
            ),
            @io.swagger.v3.oas.annotations.responses.ApiResponse(
                    responseCode = "500",
                    description = "S3 Presigning 중 서버 내부 오류",
                    content = @Content(schema = @Schema(hidden = true))
            )
    })
    @PostMapping("/upload")
    @RequestBody(
            description = "FE 요청 시 X-User-Id 헤더, AI 요청 시 X-AI-Key 헤더를 함께 전달",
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
                                              "wannabe_id": "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
                                              "player_info": { "serve_start_time": 1.23, "player_index": 0 }
                                            }"""
                            ),
                            @ExampleObject(
                                    name = "AI 요청 예시",
                                    summary = "X-AI-Key 헤더와 함께 사용",
                                    value = """
                                            {
                                              "file_name": "best1_shot.mp4",
                                              "total_analysis_id": "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb",
                                              "best_worst": "BEST1"
                                            }"""
                            )
                    }
            )
    )
    public ResponseEntity<ApiResponse<?>> getUploadPresignedUrl(
            @Parameter(description = "사용자 UUID (FE 요청 시)", in = io.swagger.v3.oas.annotations.enums.ParameterIn.HEADER)
            @RequestHeader(value = "X-User-Id", required = false) UUID userId,
            @Parameter(description = "AI 서버 API Key (AI 요청 시)", in = io.swagger.v3.oas.annotations.enums.ParameterIn.HEADER)
            @RequestHeader(value = "X-AI-Key", required = false) String aiKey,
            @org.springframework.web.bind.annotation.RequestBody JsonNode body
    ) {
        if (userId != null) {
            VideoUploadFeRequest request = objectMapper.convertValue(body, VideoUploadFeRequest.class);
            return ResponseEntity.ok(ApiResponse.ok("업로드 URL이 발급되었습니다.",
                    videoService.createFeUploadPresignedUrl(userId, request)));
        }

        if (aiKey != null) {
            VideoUploadAiRequest request = objectMapper.convertValue(body, VideoUploadAiRequest.class);
            return ResponseEntity.ok(ApiResponse.ok("업로드 URL이 발급되었습니다.",
                    videoService.createAiUploadPresignedUrl(request)));
        }

        throw new BusinessException(ErrorCode.UNAUTHORIZED);
    }

    @Operation(
            summary = "MinIO Presigned URL 발급 (영상 다운로드용)",
            description = """
                    영상 다운로드를 위한 Presigned GET URL을 발급합니다.

                    요청 주체에 따라 조회 테이블과 버킷이 달라집니다.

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
                    content = @Content(schema = @Schema(implementation = VideoDownloadResponse.class))
            ),
            @io.swagger.v3.oas.annotations.responses.ApiResponse(
                    responseCode = "400",
                    description = "헤더 누락 또는 중복",
                    content = @Content(schema = @Schema(hidden = true))
            ),
            @io.swagger.v3.oas.annotations.responses.ApiResponse(
                    responseCode = "404",
                    description = "영상을 찾을 수 없음",
                    content = @Content(schema = @Schema(hidden = true))
            ),
            @io.swagger.v3.oas.annotations.responses.ApiResponse(
                    responseCode = "500",
                    description = "S3 Presigning 중 서버 내부 오류 발생",
                    content = @Content(schema = @Schema(hidden = true))
            )
    })
    @GetMapping("/{videoId}/download")
    public ResponseEntity<ApiResponse<VideoDownloadResponse>> getDownloadPresignedUrl(
            @Parameter(description = "사용자 UUID (USER 요청 시)", in = io.swagger.v3.oas.annotations.enums.ParameterIn.HEADER)
            @RequestHeader(value = "X-User-Id", required = false) UUID userId,
            @Parameter(description = "AI 서버 API Key (AI 요청 시)", in = io.swagger.v3.oas.annotations.enums.ParameterIn.HEADER)
            @RequestHeader(value = "X-AI-Key", required = false) String aiKey,
            @Parameter(description = "다운로드할 영상의 UUID", example = "550e8400-e29b-41d4-a716-446655440000")
            @PathVariable UUID videoId
    ) {
        if ((userId == null) == (aiKey == null)) {
            throw new BusinessException(ErrorCode.INVALID_INPUT);
        }

        VideoDownloadResponse response = videoService.getDownloadPresignedUrl(videoId, userId, aiKey);
        return ResponseEntity.ok(ApiResponse.ok("다운로드 URL이 발급되었습니다.", response));
    }
}