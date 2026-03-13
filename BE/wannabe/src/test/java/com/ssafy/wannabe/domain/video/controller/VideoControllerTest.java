package com.ssafy.wannabe.domain.video.controller;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.ssafy.wannabe.common.exception.BusinessException;
import com.ssafy.wannabe.common.exception.ErrorCode;
import com.ssafy.wannabe.domain.video.dto.response.VideoDownloadResponse;
import com.ssafy.wannabe.domain.video.dto.response.VideoUploadResponse;
import com.ssafy.wannabe.domain.video.service.VideoService;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.boot.test.mock.mockito.MockBean;
import org.springframework.data.jpa.mapping.JpaMetamodelMappingContext;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;

import java.time.Instant;
import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.util.Map;
import java.util.UUID;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.isNull;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@WebMvcTest(VideoController.class)
@MockBean(JpaMetamodelMappingContext.class)
@DisplayName("VideoController 통합 테스트")
class VideoControllerTest {

    @Autowired
    private MockMvc mockMvc;

    @MockBean
    private VideoService videoService;

    @Autowired
    private ObjectMapper objectMapper;

    private static final String UPLOAD_URL = "/videos/upload";
    private static final UUID USER_ID = UUID.fromString("3fa85f64-5717-4562-b3fc-2c963f66afa6");
    private static final UUID WANNABE_ID = UUID.fromString("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa");
    private static final UUID TOTAL_ID = UUID.fromString("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb");
    private static final UUID SUB_ID = UUID.fromString("cccccccc-cccc-cccc-cccc-cccccccccccc");
    private static final Instant EXPIRES_AT = Instant.now().plusSeconds(300);
    private static final String DOWNLOAD_URL = "/videos/" + TOTAL_ID + "/download";

    // ─── FE 업로드 ────────────────────────────────────────────────────────────────

    @Nested
    @DisplayName("POST /videos/upload - FE 요청")
    class FeUpload {

        @Test
        @DisplayName("X-User-Id 헤더로 요청하면 FE 업로드 응답이 반환된다")
        void shouldReturnFeResponseWhenXUserIdHeaderPresent() throws Exception {
            // given
            VideoUploadResponse serviceResponse = new VideoUploadResponse(
                    TOTAL_ID, "total",
                    "total/" + USER_ID + "/" + TOTAL_ID + "/serve.mp4",
                    "http://localhost:9000/total/mock?X-Amz-Signature=abc",
                    Map.of("Content-Type", "video/mp4"),
                    EXPIRES_AT
            );
            given(videoService.createFeUploadPresignedUrl(any(UUID.class), any()))
                    .willReturn(serviceResponse);

            String body = objectMapper.writeValueAsString(Map.of(
                    "file_name", "serve.mp4",
                    "wannabe_id", WANNABE_ID.toString(),
                    "player_info", Map.of("serve_start_time", 1.23, "player_index", 0)
            ));

            // when & then
            mockMvc.perform(post(UPLOAD_URL)
                            .header("X-User-Id", USER_ID.toString())
                            .contentType(MediaType.APPLICATION_JSON)
                            .content(body))
                    .andExpect(status().isOk())
                    .andExpect(jsonPath("$.code").value(200))
                    .andExpect(jsonPath("$.data.analysis_id").value(TOTAL_ID.toString()))
                    .andExpect(jsonPath("$.data.bucket").value("total"))
                    .andExpect(jsonPath("$.data.upload_url").isNotEmpty());
        }

        @Test
        @DisplayName("FE 요청 시 존재하지 않는 유저면 404를 반환한다")
        void shouldReturn404WhenUserNotFound() throws Exception {
            // given
            given(videoService.createFeUploadPresignedUrl(any(UUID.class), any()))
                    .willThrow(new BusinessException(ErrorCode.USER_NOT_FOUND));

            String body = objectMapper.writeValueAsString(Map.of(
                    "file_name", "serve.mp4",
                    "wannabe_id", WANNABE_ID.toString(),
                    "player_info", Map.of("serve_start_time", 1.23, "player_index", 0)
            ));

            // when & then
            mockMvc.perform(post(UPLOAD_URL)
                            .header("X-User-Id", USER_ID.toString())
                            .contentType(MediaType.APPLICATION_JSON)
                            .content(body))
                    .andExpect(status().isNotFound())
                    .andExpect(jsonPath("$.code").value(404));
        }

        @Test
        @DisplayName("FE 요청 시 존재하지 않는 워너비면 404를 반환한다")
        void shouldReturn404WhenWannabeNotFound() throws Exception {
            // given
            given(videoService.createFeUploadPresignedUrl(any(UUID.class), any()))
                    .willThrow(new BusinessException(ErrorCode.WANNABE_NOT_FOUND));

            String body = objectMapper.writeValueAsString(Map.of(
                    "file_name", "serve.mp4",
                    "wannabe_id", WANNABE_ID.toString(),
                    "player_info", Map.of("serve_start_time", 1.23, "player_index", 0)
            ));

            // when & then
            mockMvc.perform(post(UPLOAD_URL)
                            .header("X-User-Id", USER_ID.toString())
                            .contentType(MediaType.APPLICATION_JSON)
                            .content(body))
                    .andExpect(status().isNotFound())
                    .andExpect(jsonPath("$.code").value(404));
        }
    }

    // ─── AI 업로드 ────────────────────────────────────────────────────────────────

    @Nested
    @DisplayName("POST /videos/upload - AI 요청")
    class AiUpload {

        @Test
        @DisplayName("X-AI-Key 헤더로 요청하면 AI 업로드 응답이 반환된다")
        void shouldReturnAiResponseWhenXAiKeyHeaderPresent() throws Exception {
            // given
            VideoUploadResponse serviceResponse = new VideoUploadResponse(
                    SUB_ID, "sub",
                    "sub/" + TOTAL_ID + "/" + SUB_ID + "/clip_best1.mp4",
                    "http://localhost:9000/sub/mock?X-Amz-Signature=abc",
                    Map.of("Content-Type", "video/mp4"),
                    EXPIRES_AT
            );
            given(videoService.createAiUploadPresignedUrl(any())).willReturn(serviceResponse);

            String body = objectMapper.writeValueAsString(Map.of(
                    "file_name", "clip_best1.mp4",
                    "total_analysis_id", TOTAL_ID.toString(),
                    "best_worst", "BEST1"
            ));

            // when & then
            mockMvc.perform(post(UPLOAD_URL)
                            .header("X-AI-Key", "test-ai-key")
                            .contentType(MediaType.APPLICATION_JSON)
                            .content(body))
                    .andExpect(status().isOk())
                    .andExpect(jsonPath("$.code").value(200))
                    .andExpect(jsonPath("$.data.analysis_id").value(SUB_ID.toString()))
                    .andExpect(jsonPath("$.data.bucket").value("sub"))
                    .andExpect(jsonPath("$.data.upload_url").isNotEmpty());
        }

        @Test
        @DisplayName("AI 요청 시 존재하지 않는 totalAnalysisId면 404를 반환한다")
        void shouldReturn404WhenTotalAnalysisNotFound() throws Exception {
            // given
            given(videoService.createAiUploadPresignedUrl(any()))
                    .willThrow(new BusinessException(ErrorCode.TOTAL_ANALYSIS_NOT_FOUND));

            String body = objectMapper.writeValueAsString(Map.of(
                    "file_name", "clip_best1.mp4",
                    "total_analysis_id", TOTAL_ID.toString(),
                    "best_worst", "BEST1"
            ));

            // when & then
            mockMvc.perform(post(UPLOAD_URL)
                            .header("X-AI-Key", "test-ai-key")
                            .contentType(MediaType.APPLICATION_JSON)
                            .content(body))
                    .andExpect(status().isNotFound())
                    .andExpect(jsonPath("$.code").value(404));
        }
    }

    // ─── 공통 실패 케이스 ─────────────────────────────────────────────────────────

    @Nested
    @DisplayName("POST /videos/upload - 인증 헤더 없음")
    class NoAuthHeader {

        @Test
        @DisplayName("X-User-Id, X-AI-Key 헤더가 모두 없으면 401을 반환한다")
        void shouldReturn401WhenNoAuthHeader() throws Exception {
            // given
            String body = objectMapper.writeValueAsString(Map.of(
                    "file_name", "serve.mp4",
                    "wannabe_id", WANNABE_ID.toString(),
                    "player_info", Map.of("serve_start_time", 1.23, "player_index", 0)
            ));

            // when & then
            mockMvc.perform(post(UPLOAD_URL)
                            .contentType(MediaType.APPLICATION_JSON)
                            .content(body))
                    .andExpect(status().isUnauthorized());

            verify(videoService, never()).createFeUploadPresignedUrl(any(), any());
            verify(videoService, never()).createAiUploadPresignedUrl(any());
        }

        @Test
        @DisplayName("S3 Presign 실패 시 500을 반환한다")
        void shouldReturn500WhenPresignFails() throws Exception {
            // given
            given(videoService.createFeUploadPresignedUrl(any(UUID.class), any()))
                    .willThrow(new BusinessException(ErrorCode.S3_PRESIGN_FAILED));

            String body = objectMapper.writeValueAsString(Map.of(
                    "file_name", "serve.mp4",
                    "wannabe_id", WANNABE_ID.toString(),
                    "player_info", Map.of("serve_start_time", 1.23, "player_index", 0)
            ));

            // when & then
            mockMvc.perform(post(UPLOAD_URL)
                            .header("X-User-Id", USER_ID.toString())
                            .contentType(MediaType.APPLICATION_JSON)
                            .content(body))
                    .andExpect(status().isInternalServerError())
                    .andExpect(jsonPath("$.code").value(500));
        }
    }

    // ─── USER 다운로드 ───────────────────────────────────────────────────────────

    @Nested
    @DisplayName("GET /videos/{videoId}/download - USER 요청")
    class UserDownload {

        @Test
        @DisplayName("X-User-Id 헤더로 요청하면 sub 버킷 Presigned URL이 반환된다")
        void shouldReturnSubBucketPresignedUrlWhenXUserIdHeaderPresent() throws Exception {
            // given
            VideoDownloadResponse serviceResponse = new VideoDownloadResponse(
                    SUB_ID,
                    "http://localhost:9000/sub/mock?X-Amz-Signature=abc",
                    Map.of(),
                    OffsetDateTime.now(ZoneOffset.UTC).plusSeconds(3600)
            );
            given(videoService.getDownloadPresignedUrl(any(UUID.class), any(UUID.class), isNull()))
                    .willReturn(serviceResponse);

            // when & then
            mockMvc.perform(get(DOWNLOAD_URL)
                            .header("X-User-Id", USER_ID.toString()))
                    .andExpect(status().isOk())
                    .andExpect(jsonPath("$.code").value(200))
                    .andExpect(jsonPath("$.data.video_id").value(SUB_ID.toString()))
                    .andExpect(jsonPath("$.data.presigned_url").isNotEmpty());
        }

        @Test
        @DisplayName("BEST1 SubAnalyses가 없으면 404를 반환한다")
        void shouldReturn404WhenSubAnalysisNotFound() throws Exception {
            // given
            given(videoService.getDownloadPresignedUrl(any(UUID.class), any(UUID.class), isNull()))
                    .willThrow(new BusinessException(ErrorCode.SUB_ANALYSIS_NOT_FOUND));

            // when & then
            mockMvc.perform(get(DOWNLOAD_URL)
                            .header("X-User-Id", USER_ID.toString()))
                    .andExpect(status().isNotFound())
                    .andExpect(jsonPath("$.code").value(404));
        }

        @Test
        @DisplayName("S3 Presign 실패 시 500을 반환한다")
        void shouldReturn500WhenPresignFails() throws Exception {
            // given
            given(videoService.getDownloadPresignedUrl(any(UUID.class), any(UUID.class), isNull()))
                    .willThrow(new BusinessException(ErrorCode.S3_PRESIGN_FAILED));

            // when & then
            mockMvc.perform(get(DOWNLOAD_URL)
                            .header("X-User-Id", USER_ID.toString()))
                    .andExpect(status().isInternalServerError())
                    .andExpect(jsonPath("$.code").value(500));
        }
    }

    // ─── AI 다운로드 ─────────────────────────────────────────────────────────────

    @Nested
    @DisplayName("GET /videos/{videoId}/download - AI 요청")
    class AiDownload {

        @Test
        @DisplayName("X-AI-Key 헤더로 요청하면 total 버킷 Presigned URL이 반환된다")
        void shouldReturnTotalBucketPresignedUrlWhenXAiKeyHeaderPresent() throws Exception {
            // given
            VideoDownloadResponse serviceResponse = new VideoDownloadResponse(
                    TOTAL_ID,
                    "http://localhost:9000/total/mock?X-Amz-Signature=abc",
                    Map.of(),
                    OffsetDateTime.now(ZoneOffset.UTC).plusSeconds(3600)
            );
            given(videoService.getDownloadPresignedUrl(any(UUID.class), isNull(), any(String.class)))
                    .willReturn(serviceResponse);

            // when & then
            mockMvc.perform(get(DOWNLOAD_URL)
                            .header("X-AI-Key", "test-ai-key"))
                    .andExpect(status().isOk())
                    .andExpect(jsonPath("$.code").value(200))
                    .andExpect(jsonPath("$.data.video_id").value(TOTAL_ID.toString()))
                    .andExpect(jsonPath("$.data.presigned_url").isNotEmpty());
        }

        @Test
        @DisplayName("TotalAnalyses가 없으면 404를 반환한다")
        void shouldReturn404WhenTotalAnalysisNotFound() throws Exception {
            // given
            given(videoService.getDownloadPresignedUrl(any(UUID.class), isNull(), any(String.class)))
                    .willThrow(new BusinessException(ErrorCode.TOTAL_ANALYSIS_NOT_FOUND));

            // when & then
            mockMvc.perform(get(DOWNLOAD_URL)
                            .header("X-AI-Key", "test-ai-key"))
                    .andExpect(status().isNotFound())
                    .andExpect(jsonPath("$.code").value(404));
        }
    }

    // ─── 다운로드 헤더 유효성 오류 ───────────────────────────────────────────────

    @Nested
    @DisplayName("GET /videos/{videoId}/download - 헤더 유효성 오류")
    class InvalidDownloadHeader {

        @Test
        @DisplayName("두 헤더가 모두 없으면 400을 반환한다")
        void shouldReturn400WhenBothHeadersMissing() throws Exception {
            // when & then
            mockMvc.perform(get(DOWNLOAD_URL))
                    .andExpect(status().isBadRequest());

            verify(videoService, never()).getDownloadPresignedUrl(any(), any(), any());
        }

        @Test
        @DisplayName("두 헤더가 모두 존재하면 400을 반환한다")
        void shouldReturn400WhenBothHeadersPresent() throws Exception {
            // when & then
            mockMvc.perform(get(DOWNLOAD_URL)
                            .header("X-User-Id", USER_ID.toString())
                            .header("X-AI-Key", "test-ai-key"))
                    .andExpect(status().isBadRequest());

            verify(videoService, never()).getDownloadPresignedUrl(any(), any(), any());
        }
    }
}