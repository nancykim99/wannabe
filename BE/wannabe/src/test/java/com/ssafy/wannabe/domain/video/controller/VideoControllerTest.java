package com.ssafy.wannabe.domain.video.controller;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.ssafy.wannabe.common.exception.BusinessException;
import com.ssafy.wannabe.common.exception.ErrorCode;
import com.ssafy.wannabe.domain.video.dto.request.VideoUploadCompleteRequest.UploadType;
import com.ssafy.wannabe.domain.video.dto.response.VideoUploadCompleteResponse;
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
import org.springframework.test.context.TestPropertySource;
import org.springframework.test.web.servlet.MockMvc;

import java.time.Instant;
import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.util.Map;
import java.util.UUID;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.isNull;
import static org.mockito.BDDMockito.given;
import static org.mockito.BDDMockito.willThrow;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultHandlers.print;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@WebMvcTest(VideoController.class)
@MockBean(JpaMetamodelMappingContext.class)
@TestPropertySource(properties = "ai.api-key=test-ai-key")
@DisplayName("VideoController 슬라이스 테스트")
class VideoControllerTest {

    @Autowired
    private MockMvc mockMvc;

    @MockBean
    private VideoService videoService;

    @Autowired
    private ObjectMapper objectMapper;

    private static final String VALID_AI_KEY   = "test-ai-key";
    private static final String INVALID_AI_KEY = "wrong-key";
    private static final UUID   USER_ID        = UUID.fromString("3fa85f64-5717-4562-b3fc-2c963f66afa6");
    private static final UUID   WANNABE_ID     = UUID.fromString("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa");
    private static final UUID   TOTAL_ID       = UUID.fromString("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb");
    private static final UUID   SUB_ID         = UUID.fromString("cccccccc-cccc-cccc-cccc-cccccccccccc");
    private static final Instant EXPIRES_AT    = Instant.now().plusSeconds(300);

    // ════════════════════════════════════════════════════════════════════════
    // 1. Presigned URL 발급 POST /videos/upload
    // ════════════════════════════════════════════════════════════════════════

    @Nested
    @DisplayName("Presigned URL 발급 - FE 요청")
    class FeUpload {

        private static final String URL = "/videos/upload";

        @Test
        @DisplayName("X-User-Id 헤더로 요청하면 FE 업로드 응답이 반환된다")
        void feUpload_success() throws Exception {
            VideoUploadResponse serviceResponse = new VideoUploadResponse(
                TOTAL_ID, "total",
                TOTAL_ID + "/serve.mp4",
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

            mockMvc.perform(post(URL)
                    .header("X-User-Id", USER_ID.toString())
                    .contentType(MediaType.APPLICATION_JSON)
                    .content(body))
                .andDo(print())
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.code").value(200))
                .andExpect(jsonPath("$.data.analysis_id").value(TOTAL_ID.toString()))
                .andExpect(jsonPath("$.data.bucket").value("total"))
                .andExpect(jsonPath("$.data.upload_url").isNotEmpty());
        }

        @Test
        @DisplayName("존재하지 않는 유저 → 404")
        void feUpload_userNotFound() throws Exception {
            given(videoService.createFeUploadPresignedUrl(any(UUID.class), any()))
                .willThrow(new BusinessException(ErrorCode.USER_NOT_FOUND));

            String body = objectMapper.writeValueAsString(Map.of(
                "file_name", "serve.mp4",
                "wannabe_id", WANNABE_ID.toString()
            ));

            mockMvc.perform(post(URL)
                    .header("X-User-Id", USER_ID.toString())
                    .contentType(MediaType.APPLICATION_JSON)
                    .content(body))
                .andDo(print())
                .andExpect(status().isNotFound())
                .andExpect(jsonPath("$.code").value(404));
        }

        @Test
        @DisplayName("존재하지 않는 워너비 → 404")
        void feUpload_wannabeNotFound() throws Exception {
            given(videoService.createFeUploadPresignedUrl(any(UUID.class), any()))
                .willThrow(new BusinessException(ErrorCode.WANNABE_NOT_FOUND));

            String body = objectMapper.writeValueAsString(Map.of(
                "file_name", "serve.mp4",
                "wannabe_id", WANNABE_ID.toString()
            ));

            mockMvc.perform(post(URL)
                    .header("X-User-Id", USER_ID.toString())
                    .contentType(MediaType.APPLICATION_JSON)
                    .content(body))
                .andDo(print())
                .andExpect(status().isNotFound())
                .andExpect(jsonPath("$.code").value(404));
        }

        @Test
        @DisplayName("S3 Presign 실패 → 500")
        void feUpload_s3PresignFailed() throws Exception {
            given(videoService.createFeUploadPresignedUrl(any(UUID.class), any()))
                .willThrow(new BusinessException(ErrorCode.S3_PRESIGN_FAILED));

            String body = objectMapper.writeValueAsString(Map.of(
                "file_name", "serve.mp4",
                "wannabe_id", WANNABE_ID.toString()
            ));

            mockMvc.perform(post(URL)
                    .header("X-User-Id", USER_ID.toString())
                    .contentType(MediaType.APPLICATION_JSON)
                    .content(body))
                .andDo(print())
                .andExpect(status().isInternalServerError())
                .andExpect(jsonPath("$.code").value(500));
        }
    }

    @Nested
    @DisplayName("Presigned URL 발급 - AI 요청")
    class AiUpload {

        private static final String URL = "/videos/upload";

        @Test
        @DisplayName("X-AI-Key 헤더로 요청하면 AI 업로드 응답이 반환된다")
        void aiUpload_success() throws Exception {
            VideoUploadResponse serviceResponse = new VideoUploadResponse(
                SUB_ID, "sub",
                SUB_ID + "/clip_best1.mp4",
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

            mockMvc.perform(post(URL)
                    .header("X-AI-Key", VALID_AI_KEY)
                    .contentType(MediaType.APPLICATION_JSON)
                    .content(body))
                .andDo(print())
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.code").value(200))
                .andExpect(jsonPath("$.data.analysis_id").value(SUB_ID.toString()))
                .andExpect(jsonPath("$.data.bucket").value("sub"))
                .andExpect(jsonPath("$.data.upload_url").isNotEmpty());
        }

        @Test
        @DisplayName("존재하지 않는 totalAnalysisId → 404")
        void aiUpload_totalAnalysisNotFound() throws Exception {
            given(videoService.createAiUploadPresignedUrl(any()))
                .willThrow(new BusinessException(ErrorCode.TOTAL_ANALYSIS_NOT_FOUND));

            String body = objectMapper.writeValueAsString(Map.of(
                "file_name", "clip_best1.mp4",
                "total_analysis_id", TOTAL_ID.toString(),
                "best_worst", "BEST1"
            ));

            mockMvc.perform(post(URL)
                    .header("X-AI-Key", VALID_AI_KEY)
                    .contentType(MediaType.APPLICATION_JSON)
                    .content(body))
                .andDo(print())
                .andExpect(status().isNotFound())
                .andExpect(jsonPath("$.code").value(404));
        }
    }

    @Nested
    @DisplayName("Presigned URL 발급 - 인증 헤더 없음")
    class UploadNoAuth {

        private static final String URL = "/videos/upload";

        @Test
        @DisplayName("X-User-Id, X-AI-Key 모두 없으면 401")
        void upload_noAuthHeader() throws Exception {
            String body = objectMapper.writeValueAsString(Map.of(
                "file_name", "serve.mp4",
                "wannabe_id", WANNABE_ID.toString()
            ));

            mockMvc.perform(post(URL)
                    .contentType(MediaType.APPLICATION_JSON)
                    .content(body))
                .andDo(print())
                .andExpect(status().isUnauthorized());

            verify(videoService, never()).createFeUploadPresignedUrl(any(), any());
            verify(videoService, never()).createAiUploadPresignedUrl(any());
        }
    }

    // ════════════════════════════════════════════════════════════════════════
    // 2. 업로드 완료 통보 POST /videos/upload-complete
    // ════════════════════════════════════════════════════════════════════════

    @Nested
    @DisplayName("업로드 완료 통보 - FE 요청 (upload_type: TOTAL)")
    class UploadCompleteByFe {

        private static final String URL = "/videos/upload-complete";

        @Test
        @DisplayName("정상 요청 → 200 OK, status: PROCESSING")
        void feUploadComplete_success() throws Exception {
            VideoUploadCompleteResponse serviceResponse =
                new VideoUploadCompleteResponse(TOTAL_ID, UploadType.TOTAL, "PROCESSING");
            given(videoService.notifyUploadComplete(any(), any())).willReturn(serviceResponse);

            String body = objectMapper.writeValueAsString(Map.of(
                "s3_key", TOTAL_ID + "/serve.mp4",
                "upload_type", "TOTAL"
            ));

            mockMvc.perform(post(URL)
                    .header("X-User-Id", USER_ID.toString())
                    .contentType(MediaType.APPLICATION_JSON)
                    .content(body))
                .andDo(print())
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.code").value(200))
                .andExpect(jsonPath("$.message").value("분석 요청이 완료되었습니다."))
                .andExpect(jsonPath("$.data.analysisId").value(TOTAL_ID.toString()))
                .andExpect(jsonPath("$.data.uploadType").value("TOTAL"))
                .andExpect(jsonPath("$.data.status").value("PROCESSING"));
        }

        @Test
        @DisplayName("s3_key 로 레코드 조회 실패 → 404")
        void feUploadComplete_totalAnalysisNotFound() throws Exception {
            willThrow(new BusinessException(ErrorCode.TOTAL_ANALYSIS_NOT_FOUND))
                .given(videoService).notifyUploadComplete(any(), any());

            String body = objectMapper.writeValueAsString(Map.of(
                "s3_key", TOTAL_ID + "/serve.mp4",
                "upload_type", "TOTAL"
            ));

            mockMvc.perform(post(URL)
                    .header("X-User-Id", USER_ID.toString())
                    .contentType(MediaType.APPLICATION_JSON)
                    .content(body))
                .andDo(print())
                .andExpect(status().isNotFound())
                .andExpect(jsonPath("$.code").value(404));
        }

        @Test
        @DisplayName("MinIO 파일 미존재 → 404")
        void feUploadComplete_fileNotUploaded() throws Exception {
            willThrow(new BusinessException(ErrorCode.FILE_NOT_UPLOADED))
                .given(videoService).notifyUploadComplete(any(), any());

            String body = objectMapper.writeValueAsString(Map.of(
                "s3_key", TOTAL_ID + "/serve.mp4",
                "upload_type", "TOTAL"
            ));

            mockMvc.perform(post(URL)
                    .header("X-User-Id", USER_ID.toString())
                    .contentType(MediaType.APPLICATION_JSON)
                    .content(body))
                .andDo(print())
                .andExpect(status().isNotFound())
                .andExpect(jsonPath("$.code").value(404));
        }

        @Test
        @DisplayName("이미 PROCESSING 이상 상태 (중복 요청) → 409")
        void feUploadComplete_alreadyProcessing() throws Exception {
            willThrow(new BusinessException(ErrorCode.UPLOAD_ALREADY_PROCESSING))
                .given(videoService).notifyUploadComplete(any(), any());

            String body = objectMapper.writeValueAsString(Map.of(
                "s3_key", TOTAL_ID + "/serve.mp4",
                "upload_type", "TOTAL"
            ));

            mockMvc.perform(post(URL)
                    .header("X-User-Id", USER_ID.toString())
                    .contentType(MediaType.APPLICATION_JSON)
                    .content(body))
                .andDo(print())
                .andExpect(status().isConflict())
                .andExpect(jsonPath("$.code").value(409));
        }

        @Test
        @DisplayName("AI 서버 호출 실패 → 502")
        void feUploadComplete_aiServerError() throws Exception {
            willThrow(new BusinessException(ErrorCode.AI_SERVER_ERROR))
                .given(videoService).notifyUploadComplete(any(), any());

            String body = objectMapper.writeValueAsString(Map.of(
                "s3_key", TOTAL_ID + "/serve.mp4",
                "upload_type", "TOTAL"
            ));

            mockMvc.perform(post(URL)
                    .header("X-User-Id", USER_ID.toString())
                    .contentType(MediaType.APPLICATION_JSON)
                    .content(body))
                .andDo(print())
                .andExpect(status().isBadGateway())
                .andExpect(jsonPath("$.code").value(502));
        }
    }

    @Nested
    @DisplayName("업로드 완료 통보 - AI 요청 (upload_type: SUB)")
    class UploadCompleteByAi {

        private static final String URL = "/videos/upload-complete";

        @Test
        @DisplayName("정상 요청 → 200 OK, status: PROCESSING")
        void aiUploadComplete_success() throws Exception {
            VideoUploadCompleteResponse serviceResponse =
                new VideoUploadCompleteResponse(SUB_ID, UploadType.SUB, "PROCESSING");
            given(videoService.notifyUploadComplete(any(), any())).willReturn(serviceResponse);

            String body = objectMapper.writeValueAsString(Map.of(
                "s3_key", SUB_ID + "/clip_best1.mp4",
                "upload_type", "SUB"
            ));

            mockMvc.perform(post(URL)
                    .header("X-AI-Key", VALID_AI_KEY)
                    .contentType(MediaType.APPLICATION_JSON)
                    .content(body))
                .andDo(print())
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.code").value(200))
                .andExpect(jsonPath("$.message").value("분석 요청이 완료되었습니다."))
                .andExpect(jsonPath("$.data.analysisId").value(SUB_ID.toString()))
                .andExpect(jsonPath("$.data.uploadType").value("SUB"))
                .andExpect(jsonPath("$.data.status").value("PROCESSING"));
        }

        @Test
        @DisplayName("s3_key 로 레코드 조회 실패 → 404")
        void aiUploadComplete_subAnalysisNotFound() throws Exception {
            willThrow(new BusinessException(ErrorCode.SUB_ANALYSIS_NOT_FOUND))
                .given(videoService).notifyUploadComplete(any(), any());

            String body = objectMapper.writeValueAsString(Map.of(
                "s3_key", SUB_ID + "/clip_best1.mp4",
                "upload_type", "SUB"
            ));

            mockMvc.perform(post(URL)
                    .header("X-AI-Key", VALID_AI_KEY)
                    .contentType(MediaType.APPLICATION_JSON)
                    .content(body))
                .andDo(print())
                .andExpect(status().isNotFound())
                .andExpect(jsonPath("$.code").value(404));
        }

        @Test
        @DisplayName("MinIO 파일 미존재 → 404")
        void aiUploadComplete_fileNotUploaded() throws Exception {
            willThrow(new BusinessException(ErrorCode.FILE_NOT_UPLOADED))
                .given(videoService).notifyUploadComplete(any(), any());

            String body = objectMapper.writeValueAsString(Map.of(
                "s3_key", SUB_ID + "/clip_best1.mp4",
                "upload_type", "SUB"
            ));

            mockMvc.perform(post(URL)
                    .header("X-AI-Key", VALID_AI_KEY)
                    .contentType(MediaType.APPLICATION_JSON)
                    .content(body))
                .andDo(print())
                .andExpect(status().isNotFound())
                .andExpect(jsonPath("$.code").value(404));
        }

        @Test
        @DisplayName("이미 PROCESSING 이상 상태 (중복 요청) → 409")
        void aiUploadComplete_alreadyProcessing() throws Exception {
            willThrow(new BusinessException(ErrorCode.UPLOAD_ALREADY_PROCESSING))
                .given(videoService).notifyUploadComplete(any(), any());

            String body = objectMapper.writeValueAsString(Map.of(
                "s3_key", SUB_ID + "/clip_best1.mp4",
                "upload_type", "SUB"
            ));

            mockMvc.perform(post(URL)
                    .header("X-AI-Key", VALID_AI_KEY)
                    .contentType(MediaType.APPLICATION_JSON)
                    .content(body))
                .andDo(print())
                .andExpect(status().isConflict())
                .andExpect(jsonPath("$.code").value(409));
        }

        @Test
        @DisplayName("AI 서버 호출 실패 → 502")
        void aiUploadComplete_aiServerError() throws Exception {
            willThrow(new BusinessException(ErrorCode.AI_SERVER_ERROR))
                .given(videoService).notifyUploadComplete(any(), any());

            String body = objectMapper.writeValueAsString(Map.of(
                "s3_key", SUB_ID + "/clip_best1.mp4",
                "upload_type", "SUB"
            ));

            mockMvc.perform(post(URL)
                    .header("X-AI-Key", VALID_AI_KEY)
                    .contentType(MediaType.APPLICATION_JSON)
                    .content(body))
                .andDo(print())
                .andExpect(status().isBadGateway())
                .andExpect(jsonPath("$.code").value(502));
        }
    }

    @Nested
    @DisplayName("업로드 완료 통보 - 인증 실패")
    class UploadCompleteAuth {

        private static final String URL = "/videos/upload-complete";

        @Test
        @DisplayName("X-User-Id, X-AI-Key 모두 없으면 401")
        void uploadComplete_noAuthHeader() throws Exception {
            String body = objectMapper.writeValueAsString(Map.of(
                "s3_key", TOTAL_ID + "/serve.mp4",
                "upload_type", "TOTAL"
            ));

            mockMvc.perform(post(URL)
                    .contentType(MediaType.APPLICATION_JSON)
                    .content(body))
                .andDo(print())
                .andExpect(status().isUnauthorized())
                .andExpect(jsonPath("$.code").value(401));

            verify(videoService, never()).notifyUploadComplete(any(), any());
        }

        @Test
        @DisplayName("X-AI-Key 값 불일치 → 401")
        void uploadComplete_invalidAiKey() throws Exception {
            String body = objectMapper.writeValueAsString(Map.of(
                "s3_key", SUB_ID + "/clip_best1.mp4",
                "upload_type", "SUB"
            ));

            mockMvc.perform(post(URL)
                    .header("X-AI-Key", INVALID_AI_KEY)
                    .contentType(MediaType.APPLICATION_JSON)
                    .content(body))
                .andDo(print())
                .andExpect(status().isUnauthorized())
                .andExpect(jsonPath("$.code").value(401));

            verify(videoService, never()).notifyUploadComplete(any(), any());
        }

        @Test
        @DisplayName("s3_key 필드 누락 → 400")
        void uploadComplete_missingS3Key() throws Exception {
            String body = objectMapper.writeValueAsString(Map.of(
                "upload_type", "TOTAL"
            ));

            mockMvc.perform(post(URL)
                    .header("X-User-Id", USER_ID.toString())
                    .contentType(MediaType.APPLICATION_JSON)
                    .content(body))
                .andDo(print())
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.code").value(400));

            verify(videoService, never()).notifyUploadComplete(any(), any());
        }

        @Test
        @DisplayName("upload_type 필드 누락 → 400")
        void uploadComplete_missingUploadType() throws Exception {
            String body = objectMapper.writeValueAsString(Map.of(
                "s3_key", TOTAL_ID + "/serve.mp4"
            ));

            mockMvc.perform(post(URL)
                    .header("X-User-Id", USER_ID.toString())
                    .contentType(MediaType.APPLICATION_JSON)
                    .content(body))
                .andDo(print())
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.code").value(400));

            verify(videoService, never()).notifyUploadComplete(any(), any());
        }

        @Test
        @DisplayName("upload_type 유효하지 않은 값 → 400")
        void uploadComplete_invalidUploadType() throws Exception {
            String body = "{\"s3_key\": \"" + TOTAL_ID + "/serve.mp4\", \"upload_type\": \"INVALID\"}";

            mockMvc.perform(post(URL)
                    .header("X-User-Id", USER_ID.toString())
                    .contentType(MediaType.APPLICATION_JSON)
                    .content(body))
                .andDo(print())
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.code").value(400));

            verify(videoService, never()).notifyUploadComplete(any(), any());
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