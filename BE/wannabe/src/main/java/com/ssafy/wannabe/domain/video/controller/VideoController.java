package com.ssafy.wannabe.domain.video.controller;

import com.ssafy.wannabe.common.response.ApiResponse;
import com.ssafy.wannabe.domain.video.dto.request.VideoUploadRequest;
import com.ssafy.wannabe.domain.video.dto.response.VideoUploadResponse;
import com.ssafy.wannabe.domain.video.service.VideoService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.Parameter;
import io.swagger.v3.oas.annotations.media.Content;
import io.swagger.v3.oas.annotations.media.Schema;
import io.swagger.v3.oas.annotations.responses.ApiResponses;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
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

    @Operation(
            summary = "MinIO Presigned URL 발급 (영상 업로드용)",
            description = """
                    영상 업로드를 위한 Presigned PUT URL을 발급합니다.

                    **처리 순서**
                    1. Video 레코드를 DB에 생성합니다 (status = `UPLOADING`).
                    2. S3 Key 형식: `videos/{videoId}/{fileName}`
                    3. 15분 유효한 Presigned PUT URL을 반환합니다.

                    **FE 업로드 방법**
                    ```
                    PUT {uploadUrl}
                    Content-Type: video/mp4
                    Body: <binary video data>
                    ```
                    > ⚠️ Content-Type 헤더가 서명에 포함되므로 반드시 `video/mp4`를 명시해야 합니다.
                    """
    )
    @ApiResponses({
            @io.swagger.v3.oas.annotations.responses.ApiResponse(
                    responseCode = "200",
                    description = "Presigned URL 발급 성공",
                    content = @Content(schema = @Schema(implementation = VideoUploadResponse.class))
            ),
            @io.swagger.v3.oas.annotations.responses.ApiResponse(
                    responseCode = "400",
                    description = "잘못된 요청 (fileName 누락, 유효하지 않은 kind 값, X-User-Id 헤더 누락 등)",
                    content = @Content(schema = @Schema(hidden = true))
            ),
            @io.swagger.v3.oas.annotations.responses.ApiResponse(
                    responseCode = "404",
                    description = "사용자를 찾을 수 없음 (X-User-Id에 해당하는 유저 없음)",
                    content = @Content(schema = @Schema(hidden = true))
            ),
            @io.swagger.v3.oas.annotations.responses.ApiResponse(
                    responseCode = "500",
                    description = "S3 Presigning 중 서버 내부 오류 발생",
                    content = @Content(schema = @Schema(hidden = true))
            )
    })
    @PostMapping("/upload")
    public ResponseEntity<ApiResponse<VideoUploadResponse>> getUploadPresignedUrl(
            @Parameter(
                    name = "X-User-Id",
                    description = "사용자 UUID",
                    required = true,
                    example = "3fa85f64-5717-4562-b3fc-2c963f66afa6",
                    in = io.swagger.v3.oas.annotations.enums.ParameterIn.HEADER
            )
            @RequestHeader("X-User-Id") UUID userId,
            @RequestBody @Valid VideoUploadRequest request
    ) {
        VideoUploadResponse response = videoService.createUploadPresignedUrl(userId, request);
        return ResponseEntity.ok(ApiResponse.ok("업로드 URL이 생성되었습니다", response));
    }
}
