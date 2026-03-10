package com.ssafy.wannabe.domain.video.controller;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.ssafy.wannabe.common.exception.BusinessException;
import com.ssafy.wannabe.common.exception.ErrorCode;
import com.ssafy.wannabe.domain.video.dto.request.VideoUploadRequest;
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
import java.util.Map;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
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

    private static final String URL = "/videos/upload";
    private static final UUID USER_ID = UUID.fromString("3fa85f64-5717-4562-b3fc-2c963f66afa6");
    private static final UUID VIDEO_ID = UUID.randomUUID();

    // ─── 성공 케이스 ──────────────────────────────────────────────────────────────

    @Nested
    @DisplayName("POST /videos/upload - 성공")
    class Success {

        @Test
        @DisplayName("유효한 요청이면 200 OK와 uploadUrl, expiresAt을 포함한 ApiResponse를 반환한다")
        void shouldReturn200WithUploadResponse() throws Exception {
            // given
            Instant expiresAt = Instant.now().plusSeconds(900);
            VideoUploadResponse serviceResponse = new VideoUploadResponse(
                    VIDEO_ID,
                    "http://localhost:9000/videos/mock-key?X-Amz-Signature=abc",
                    expiresAt
            );

            given(videoService.createUploadPresignedUrl(any(UUID.class), any(VideoUploadRequest.class)))
                    .willReturn(serviceResponse);

            String requestBody = objectMapper.writeValueAsString(
                    Map.of("fileName", "swing.mp4", "kind", "TARGET"));

            // when & then
            String responseBody = mockMvc.perform(post(URL)
                            .header("X-User-Id", USER_ID.toString())
                            .contentType(MediaType.APPLICATION_JSON)
                            .content(requestBody))
                    .andExpect(status().isOk())
                    .andExpect(content().contentType(MediaType.APPLICATION_JSON))
                    .andExpect(jsonPath("$.code").value(200))
                    .andExpect(jsonPath("$.data.videoId").value(VIDEO_ID.toString()))
                    .andExpect(jsonPath("$.data.uploadUrl").isNotEmpty())
                    .andExpect(jsonPath("$.data.expiresAt").isNotEmpty())
                    .andReturn()
                    .getResponse()
                    .getContentAsString();

            // ApiResponse 구조 검증 (AssertJ)
            var parsed = objectMapper.readTree(responseBody);
            assertThat(parsed.get("code").asInt()).isEqualTo(200);
            assertThat(parsed.get("data").get("uploadUrl").asText())
                    .contains("X-Amz-Signature");
        }

        @Test
        @DisplayName("kind=WANNABES 도 정상적으로 처리된다")
        void shouldAcceptWannabesKind() throws Exception {
            // given
            given(videoService.createUploadPresignedUrl(any(UUID.class), any(VideoUploadRequest.class)))
                    .willReturn(new VideoUploadResponse(
                            VIDEO_ID,
                            "http://localhost:9000/videos/mock-key?X-Amz-Signature=abc",
                            Instant.now().plusSeconds(900)
                    ));

            String requestBody = objectMapper.writeValueAsString(
                    Map.of("fileName", "athlete.mp4", "kind", "WANNABES"));

            // when & then
            mockMvc.perform(post(URL)
                            .header("X-User-Id", USER_ID.toString())
                            .contentType(MediaType.APPLICATION_JSON)
                            .content(requestBody))
                    .andExpect(status().isOk())
                    .andExpect(jsonPath("$.data.videoId").value(VIDEO_ID.toString()));
        }
    }

    // ─── 실패 케이스 ──────────────────────────────────────────────────────────────

    @Nested
    @DisplayName("POST /videos/upload - 실패: 헤더 누락")
    class MissingHeader {

        @Test
        @DisplayName("X-User-Id 헤더가 없으면 400 Bad Request를 반환한다")
        void shouldReturn400WhenXUserIdHeaderMissing() throws Exception {
            // given
            String requestBody = objectMapper.writeValueAsString(
                    Map.of("fileName", "swing.mp4", "kind", "TARGET"));

            // when & then
            mockMvc.perform(post(URL)
                            .contentType(MediaType.APPLICATION_JSON)
                            .content(requestBody))
                    .andExpect(status().isBadRequest())
                    .andExpect(jsonPath("$.code").value(400));

            verify(videoService, never())
                    .createUploadPresignedUrl(any(), any());
        }
    }

    @Nested
    @DisplayName("POST /videos/upload - 실패: 요청 바디 검증")
    class ValidationFailure {

        @Test
        @DisplayName("fileName이 빈 문자열이면 400 Bad Request를 반환한다")
        void shouldReturn400WhenFileNameIsBlank() throws Exception {
            // given
            String requestBody = objectMapper.writeValueAsString(
                    Map.of("fileName", "", "kind", "TARGET"));

            // when & then
            mockMvc.perform(post(URL)
                            .header("X-User-Id", USER_ID.toString())
                            .contentType(MediaType.APPLICATION_JSON)
                            .content(requestBody))
                    .andExpect(status().isBadRequest())
                    .andExpect(jsonPath("$.code").value(400));

            verify(videoService, never())
                    .createUploadPresignedUrl(any(), any());
        }

        @Test
        @DisplayName("fileName이 없으면 400 Bad Request를 반환한다")
        void shouldReturn400WhenFileNameIsMissing() throws Exception {
            // given
            String requestBody = objectMapper.writeValueAsString(
                    Map.of("kind", "TARGET"));

            // when & then
            mockMvc.perform(post(URL)
                            .header("X-User-Id", USER_ID.toString())
                            .contentType(MediaType.APPLICATION_JSON)
                            .content(requestBody))
                    .andExpect(status().isBadRequest())
                    .andExpect(jsonPath("$.code").value(400))
                    .andExpect(jsonPath("$.message").isNotEmpty());

            verify(videoService, never())
                    .createUploadPresignedUrl(any(), any());
        }

        @Test
        @DisplayName("kind가 유효하지 않은 값이면 400 Bad Request를 반환한다")
        void shouldReturn400WhenKindIsInvalid() throws Exception {
            // given - TARGET/WANNABES 이외의 값
            String requestBody = """
                    {"fileName": "swing.mp4", "kind": "INVALID_KIND"}
                    """;

            // when & then
            mockMvc.perform(post(URL)
                            .header("X-User-Id", USER_ID.toString())
                            .contentType(MediaType.APPLICATION_JSON)
                            .content(requestBody))
                    .andExpect(status().isBadRequest())
                    .andExpect(jsonPath("$.code").value(400));

            verify(videoService, never())
                    .createUploadPresignedUrl(any(), any());
        }

        @Test
        @DisplayName("kind가 없으면 400 Bad Request를 반환한다")
        void shouldReturn400WhenKindIsMissing() throws Exception {
            // given
            String requestBody = objectMapper.writeValueAsString(
                    Map.of("fileName", "swing.mp4"));

            // when & then
            mockMvc.perform(post(URL)
                            .header("X-User-Id", USER_ID.toString())
                            .contentType(MediaType.APPLICATION_JSON)
                            .content(requestBody))
                    .andExpect(status().isBadRequest())
                    .andExpect(jsonPath("$.code").value(400));

            verify(videoService, never())
                    .createUploadPresignedUrl(any(), any());
        }
    }

    @Nested
    @DisplayName("POST /videos/upload - 실패: 서비스 예외 전파")
    class ServiceException {

        @Test
        @DisplayName("유저가 없으면 404 Not Found를 반환한다")
        void shouldReturn404WhenUserNotFound() throws Exception {
            // given
            given(videoService.createUploadPresignedUrl(any(UUID.class), any(VideoUploadRequest.class)))
                    .willThrow(new BusinessException(ErrorCode.USER_NOT_FOUND));

            String requestBody = objectMapper.writeValueAsString(
                    Map.of("fileName", "swing.mp4", "kind", "TARGET"));

            // when & then
            mockMvc.perform(post(URL)
                            .header("X-User-Id", USER_ID.toString())
                            .contentType(MediaType.APPLICATION_JSON)
                            .content(requestBody))
                    .andExpect(status().isNotFound())
                    .andExpect(jsonPath("$.code").value(404));
        }

        @Test
        @DisplayName("Presigned URL 생성 실패 시 500을 반환한다")
        void shouldReturn500WhenPresignFails() throws Exception {
            // given
            given(videoService.createUploadPresignedUrl(any(UUID.class), any(VideoUploadRequest.class)))
                    .willThrow(new BusinessException(ErrorCode.S3_PRESIGN_FAILED));

            String requestBody = objectMapper.writeValueAsString(
                    Map.of("fileName", "swing.mp4", "kind", "TARGET"));

            // when & then
            mockMvc.perform(post(URL)
                            .header("X-User-Id", USER_ID.toString())
                            .contentType(MediaType.APPLICATION_JSON)
                            .content(requestBody))
                    .andExpect(status().isInternalServerError())
                    .andExpect(jsonPath("$.code").value(500));
        }
    }
}
