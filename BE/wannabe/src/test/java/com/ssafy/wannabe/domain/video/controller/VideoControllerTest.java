package com.ssafy.wannabe.domain.video.controller;

import static org.mockito.ArgumentMatchers.*;
import static org.mockito.BDDMockito.*;
import static org.mockito.Mockito.reset;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultHandlers.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.util.List;
import java.util.Map;
import java.util.UUID;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.boot.test.mock.mockito.MockBean;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Import;
import org.springframework.data.jpa.mapping.JpaMetamodelMappingContext;
import org.springframework.http.MediaType;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.annotation.web.configurers.AbstractHttpConfigurer;
import org.springframework.security.test.context.support.WithMockUser;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.test.context.TestPropertySource;
import org.springframework.test.web.servlet.MockMvc;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.ssafy.wannabe.common.exception.BusinessException;
import com.ssafy.wannabe.common.exception.ErrorCode;
import com.ssafy.wannabe.common.jwt.JwtService;
import com.ssafy.wannabe.domain.video.dto.request.VideoUploadCompleteRequest.UploadType;
import com.ssafy.wannabe.domain.video.dto.response.VideoDownloadResponse;
import com.ssafy.wannabe.domain.video.dto.response.VideoUploadCompleteResponse;
import com.ssafy.wannabe.domain.video.dto.response.VideoUploadResponse;
import com.ssafy.wannabe.domain.video.dto.response.VideoUploadResponse.PartPresignedUrl;
import com.ssafy.wannabe.domain.video.service.VideoService;

@WebMvcTest(VideoController.class)
@MockBean(JpaMetamodelMappingContext.class)
@Import(VideoControllerTest.TestSecurityConfig.class)
@TestPropertySource(properties = "ai.api-key=test-ai-key")
@DisplayName("VideoController 슬라이스 테스트")
class VideoControllerTest {

	/**
	 * 테스트용 Security 설정
	 * - 모든 경로 permitAll (컨트롤러에서 X-User-Id / X-AI-Key 검증)
	 * - CSRF 비활성화
	 */
	@TestConfiguration
	static class TestSecurityConfig {
		@Bean
		public SecurityFilterChain testFilterChain(HttpSecurity http) throws Exception {
			http
				.csrf(AbstractHttpConfigurer::disable)
				.authorizeHttpRequests(auth -> auth
					.anyRequest().permitAll()
				);
			return http.build();
		}
	}

	@Autowired
	private MockMvc mockMvc;

	@MockBean
	private JwtService jwtService;

	@MockBean
	private VideoService videoService;

	@Autowired
	private ObjectMapper objectMapper;

	private static final String VALID_AI_KEY = "test-ai-key";
	private static final String INVALID_AI_KEY = "wrong-key";
	private static final UUID USER_ID = UUID.fromString("3fa85f64-5717-4562-b3fc-2c963f66afa6");
	private static final UUID WANNABE_ID = UUID.fromString("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa");
	private static final UUID TOTAL_ID = UUID.fromString("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb");
	private static final String DOWNLOAD_URL = "/videos/" + TOTAL_ID + "/download";
	private static final UUID SUB_ID = UUID.fromString("cccccccc-cccc-cccc-cccc-cccccccccccc");
	private static final String MOCK_UPLOAD_ID = "2~MockUploadId";

	// ════════════════════════════════════════════════════════════════════════
	// 1. Multipart 업로드 시작 POST /videos/multipart/start
	// ════════════════════════════════════════════════════════════════════════

	@Nested
	@DisplayName("Multipart 업로드 시작 - FE 요청")
	class FeUpload {

		private static final String URL = "/videos/multipart/start";

		@BeforeEach
		void setUp() {
			reset(videoService);
		}

		@Test
		@WithMockUser
		@DisplayName("X-User-Id 헤더로 요청하면 FE Multipart 업로드 응답이 반환된다")
		void feUpload_success() throws Exception {
			VideoUploadResponse serviceResponse = new VideoUploadResponse(
				TOTAL_ID, "total",
				TOTAL_ID + "/serve.mp4",
				MOCK_UPLOAD_ID,
				List.of(
					new PartPresignedUrl(1, "http://localhost:9000/total/mock?partNumber=1&uploadId=mock"),
					new PartPresignedUrl(2, "http://localhost:9000/total/mock?partNumber=2&uploadId=mock"),
					new PartPresignedUrl(3, "http://localhost:9000/total/mock?partNumber=3&uploadId=mock")
				)
			);
			given(videoService.startFeMultipartUpload(any(UUID.class), any()))
				.willReturn(serviceResponse);

			String body = objectMapper.writeValueAsString(Map.of(
				"file_name", "serve.mp4",
				"wannabe_id", WANNABE_ID.toString(),
				"part_count", 3,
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
				.andExpect(jsonPath("$.data.upload_id").value(MOCK_UPLOAD_ID))
				.andExpect(jsonPath("$.data.parts").isArray())
				.andExpect(jsonPath("$.data.parts.length()").value(3));
		}

		@Test
		@WithMockUser
		@DisplayName("존재하지 않는 유저 → 404")
		void feUpload_userNotFound() throws Exception {
			given(videoService.startFeMultipartUpload(any(UUID.class), any()))
				.willThrow(new BusinessException(ErrorCode.USER_NOT_FOUND));

			String body = objectMapper.writeValueAsString(Map.of(
				"file_name", "serve.mp4",
				"wannabe_id", WANNABE_ID.toString(),
				"part_count", 3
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
		@WithMockUser
		@DisplayName("존재하지 않는 워너비 → 404")
		void feUpload_wannabeNotFound() throws Exception {
			given(videoService.startFeMultipartUpload(any(UUID.class), any()))
				.willThrow(new BusinessException(ErrorCode.WANNABE_NOT_FOUND));

			String body = objectMapper.writeValueAsString(Map.of(
				"file_name", "serve.mp4",
				"wannabe_id", WANNABE_ID.toString(),
				"part_count", 3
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
		@WithMockUser
		@DisplayName("S3 Multipart 시작 실패 → 500")
		void feUpload_s3PresignFailed() throws Exception {
			given(videoService.startFeMultipartUpload(any(UUID.class), any()))
				.willThrow(new BusinessException(ErrorCode.S3_PRESIGN_FAILED));

			String body = objectMapper.writeValueAsString(Map.of(
				"file_name", "serve.mp4",
				"wannabe_id", WANNABE_ID.toString(),
				"part_count", 3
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
	@DisplayName("Multipart 업로드 시작 - AI 요청")
	class AiUpload {

		private static final String URL = "/videos/multipart/start";

		@BeforeEach
		void setUp() {
			reset(videoService);
		}

		@Test
		@DisplayName("X-AI-Key 헤더로 요청하면 AI Multipart 업로드 응답이 반환된다")
		void aiUpload_success() throws Exception {
			VideoUploadResponse serviceResponse = new VideoUploadResponse(
				SUB_ID, "sub",
				SUB_ID + "/clip_best1.mp4",
				MOCK_UPLOAD_ID,
				List.of(
					new PartPresignedUrl(1, "http://localhost:9000/sub/mock?partNumber=1&uploadId=mock"),
					new PartPresignedUrl(2, "http://localhost:9000/sub/mock?partNumber=2&uploadId=mock"),
					new PartPresignedUrl(3, "http://localhost:9000/sub/mock?partNumber=3&uploadId=mock")
				)
			);
			given(videoService.startAiMultipartUpload(any())).willReturn(serviceResponse);

			String body = objectMapper.writeValueAsString(Map.of(
				"file_name", "clip_best1.mp4",
				"total_analysis_id", TOTAL_ID.toString(),
				"best_worst", "BEST1",
				"part_count", 3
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
				.andExpect(jsonPath("$.data.upload_id").value(MOCK_UPLOAD_ID))
				.andExpect(jsonPath("$.data.parts").isArray())
				.andExpect(jsonPath("$.data.parts.length()").value(3));
		}

		@Test
		@DisplayName("존재하지 않는 totalAnalysisId → 404")
		void aiUpload_totalAnalysisNotFound() throws Exception {
			given(videoService.startAiMultipartUpload(any()))
				.willThrow(new BusinessException(ErrorCode.TOTAL_ANALYSIS_NOT_FOUND));

			String body = objectMapper.writeValueAsString(Map.of(
				"file_name", "clip_best1.mp4",
				"total_analysis_id", TOTAL_ID.toString(),
				"best_worst", "BEST1",
				"part_count", 3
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
	@DisplayName("Multipart 업로드 시작 - 인증 헤더 없음")
	class UploadNoAuth {

		private static final String URL = "/videos/multipart/start";

		@BeforeEach
		void setUp() {
			reset(videoService);
		}

		@Test
		@DisplayName("X-User-Id, X-AI-Key 모두 없으면 401")
		void upload_noAuthHeader() throws Exception {
			String body = objectMapper.writeValueAsString(Map.of(
				"file_name", "serve.mp4",
				"wannabe_id", WANNABE_ID.toString(),
				"part_count", 3
			));

			mockMvc.perform(post(URL)

					.contentType(MediaType.APPLICATION_JSON)
					.content(body))
				.andDo(print())
				.andExpect(status().isUnauthorized())
				.andExpect(jsonPath("$.code").value(401));

			verify(videoService, never()).startFeMultipartUpload(any(), any());
			verify(videoService, never()).startAiMultipartUpload(any());
		}
	}

	// ════════════════════════════════════════════════════════════════════════
	// 기존 upload-complete, download 테스트는 변경 없이 유지
	// ════════════════════════════════════════════════════════════════════════

	@Nested
	@DisplayName("업로드 완료 통보 - FE 요청")
	class NotifyUploadCompleteFe {

		private static final String URL = "/videos/upload-complete";

		@BeforeEach
		void setUp() {
			reset(videoService);
		}

		@Test
		@WithMockUser
		@DisplayName("FE 요청 → 분석 시작 완료 응답")
		void feUploadComplete_success() throws Exception {
			VideoUploadCompleteResponse serviceResponse =
				VideoUploadCompleteResponse.of(TOTAL_ID, UploadType.TOTAL);
			given(videoService.notifyUploadComplete(any(UUID.class), any()))
				.willReturn(serviceResponse);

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
				.andExpect(jsonPath("$.data.analysisId").value(TOTAL_ID.toString()))
				.andExpect(jsonPath("$.data.status").value("PROCESSING"));
		}
	}

	@Nested
	@DisplayName("업로드 완료 통보 - AI 요청")
	class NotifyUploadCompleteAi {

		private static final String URL = "/videos/upload-complete";

		@BeforeEach
		void setUp() {
			reset(videoService);
		}

		@Test
		@DisplayName("AI 요청 → 클립 분석 시작 완료 응답")
		void aiUploadComplete_success() throws Exception {
			VideoUploadCompleteResponse serviceResponse =
				VideoUploadCompleteResponse.of(SUB_ID, UploadType.SUB);
			given(videoService.notifyUploadComplete(isNull(), any()))
				.willReturn(serviceResponse);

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
				.andExpect(jsonPath("$.data.analysisId").value(SUB_ID.toString()))
				.andExpect(jsonPath("$.data.status").value("PROCESSING"));
		}

		@Test
		@DisplayName("AI 서버 호출 실패 → 502")
		void aiUploadComplete_aiServerError() throws Exception {
			given(videoService.notifyUploadComplete(isNull(), any()))
				.willThrow(new BusinessException(ErrorCode.AI_SERVER_ERROR));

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

		@BeforeEach
		void setUp() {
			reset(videoService);
		}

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
		@WithMockUser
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
		@WithMockUser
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
		@WithMockUser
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

		@BeforeEach
		void setUp() {
			reset(videoService);
		}

		@Test
		@WithMockUser
		@DisplayName("X-User-Id 헤더로 요청하면 sub 버킷 Presigned URL이 반환된다")
		void shouldReturnSubBucketPresignedUrlWhenXUserIdHeaderPresent() throws Exception {
			VideoDownloadResponse serviceResponse = new VideoDownloadResponse(
				SUB_ID,
				"http://localhost:9000/sub/mock?X-Amz-Signature=abc",
				Map.of(),
				OffsetDateTime.now(ZoneOffset.UTC).plusSeconds(3600)
			);
			given(videoService.getDownloadPresignedUrl(any(UUID.class), any(UUID.class), isNull()))
				.willReturn(serviceResponse);

			mockMvc.perform(get(DOWNLOAD_URL)
					.header("X-User-Id", USER_ID.toString()))
				.andExpect(status().isOk())
				.andExpect(jsonPath("$.code").value(200))
				.andExpect(jsonPath("$.data.video_id").value(SUB_ID.toString()))
				.andExpect(jsonPath("$.data.presigned_url").isNotEmpty());
		}

		@Test
		@WithMockUser
		@DisplayName("BEST1 SubAnalyses가 없으면 404를 반환한다")
		void shouldReturn404WhenSubAnalysisNotFound() throws Exception {
			given(videoService.getDownloadPresignedUrl(any(UUID.class), any(UUID.class), isNull()))
				.willThrow(new BusinessException(ErrorCode.SUB_ANALYSIS_NOT_FOUND));

			mockMvc.perform(get(DOWNLOAD_URL)
					.header("X-User-Id", USER_ID.toString()))
				.andExpect(status().isNotFound())
				.andExpect(jsonPath("$.code").value(404));
		}

		@Test
		@WithMockUser
		@DisplayName("S3 Presign 실패 시 500을 반환한다")
		void shouldReturn500WhenPresignFails() throws Exception {
			given(videoService.getDownloadPresignedUrl(any(UUID.class), any(UUID.class), isNull()))
				.willThrow(new BusinessException(ErrorCode.S3_PRESIGN_FAILED));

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

		@BeforeEach
		void setUp() {
			reset(videoService);
		}

		@Test
		@DisplayName("X-AI-Key 헤더로 요청하면 total 버킷 Presigned URL이 반환된다")
		void shouldReturnTotalBucketPresignedUrlWhenXAiKeyHeaderPresent() throws Exception {
			VideoDownloadResponse serviceResponse = new VideoDownloadResponse(
				TOTAL_ID,
				"http://localhost:9000/total/mock?X-Amz-Signature=abc",
				Map.of(),
				OffsetDateTime.now(ZoneOffset.UTC).plusSeconds(3600)
			);
			given(videoService.getDownloadPresignedUrl(any(UUID.class), isNull(), any(String.class)))
				.willReturn(serviceResponse);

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
			given(videoService.getDownloadPresignedUrl(any(UUID.class), isNull(), any(String.class)))
				.willThrow(new BusinessException(ErrorCode.TOTAL_ANALYSIS_NOT_FOUND));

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

		@BeforeEach
		void setUp() {
			reset(videoService);
		}

		@Test
		@WithMockUser
		@DisplayName("두 헤더가 모두 없으면 400을 반환한다")
		void shouldReturn400WhenBothHeadersMissing() throws Exception {
			mockMvc.perform(get(DOWNLOAD_URL))
				.andExpect(status().isBadRequest());

			verify(videoService, never()).getDownloadPresignedUrl(any(), any(), any());
		}

		@Test
		@DisplayName("두 헤더가 모두 존재하면 400을 반환한다")
		void shouldReturn400WhenBothHeadersPresent() throws Exception {
			mockMvc.perform(get(DOWNLOAD_URL)
					.header("X-User-Id", USER_ID.toString())
					.header("X-AI-Key", "test-ai-key"))
				.andExpect(status().isBadRequest());

			verify(videoService, never()).getDownloadPresignedUrl(any(), any(), any());
		}
	}

	// ─── Multipart Abort ────────────────────────────────────────────────────────

	@Nested
	@DisplayName("POST /videos/multipart/abort - Multipart 업로드 중단")
	class MultipartAbort {

		private static final String URL = "/videos/multipart/abort";

		@BeforeEach
		void setUp() {
			reset(videoService);
		}

		@Test
		@WithMockUser
		@DisplayName("FE 요청 - 정상 중단")
		void abort_success_fe() throws Exception {
			doNothing().when(videoService).abortMultipartUpload(any());

			String body = objectMapper.writeValueAsString(Map.of(
				"upload_id", "2~MockUploadId",
				"object_key", TOTAL_ID + "/serve.mp4",
				"bucket", "total"
			));

			mockMvc.perform(post(URL)

					.header("X-User-Id", USER_ID.toString())
					.contentType(MediaType.APPLICATION_JSON)
					.content(body))
				.andDo(print())
				.andExpect(status().isOk())
				.andExpect(jsonPath("$.code").value(200));
		}

		@Test
		@DisplayName("AI 요청 - 정상 중단")
		void abort_success_ai() throws Exception {
			doNothing().when(videoService).abortMultipartUpload(any());

			String body = objectMapper.writeValueAsString(Map.of(
				"upload_id", "2~MockUploadId",
				"object_key", SUB_ID + "/clip_best1.mp4",
				"bucket", "sub"
			));

			mockMvc.perform(post(URL)

					.header("X-AI-Key", VALID_AI_KEY)
					.contentType(MediaType.APPLICATION_JSON)
					.content(body))
				.andDo(print())
				.andExpect(status().isOk())
				.andExpect(jsonPath("$.code").value(200));
		}

		@Test
		@DisplayName("X-User-Id, X-AI-Key 모두 없으면 401")
		void abort_noAuthHeader() throws Exception {
			String body = objectMapper.writeValueAsString(Map.of(
				"upload_id", "2~MockUploadId",
				"object_key", TOTAL_ID + "/serve.mp4",
				"bucket", "total"
			));

			mockMvc.perform(post(URL)

					.contentType(MediaType.APPLICATION_JSON)
					.content(body))
				.andDo(print())
				.andExpect(status().isUnauthorized())
				.andExpect(jsonPath("$.code").value(401));

			verify(videoService, never()).abortMultipartUpload(any());
		}

		@Test
		@DisplayName("X-AI-Key 값 불일치 → 401")
		void abort_invalidAiKey() throws Exception {
			String body = objectMapper.writeValueAsString(Map.of(
				"upload_id", "2~MockUploadId",
				"object_key", SUB_ID + "/clip_best1.mp4",
				"bucket", "sub"
			));

			mockMvc.perform(post(URL)

					.header("X-AI-Key", INVALID_AI_KEY)
					.contentType(MediaType.APPLICATION_JSON)
					.content(body))
				.andDo(print())
				.andExpect(status().isUnauthorized())
				.andExpect(jsonPath("$.code").value(401));

			verify(videoService, never()).abortMultipartUpload(any());
		}

		@Test
		@WithMockUser
		@DisplayName("upload_id 누락 → 400")
		void abort_missingUploadId() throws Exception {
			String body = objectMapper.writeValueAsString(Map.of(
				"object_key", TOTAL_ID + "/serve.mp4",
				"bucket", "total"
			));

			mockMvc.perform(post(URL)

					.header("X-User-Id", USER_ID.toString())
					.contentType(MediaType.APPLICATION_JSON)
					.content(body))
				.andDo(print())
				.andExpect(status().isBadRequest())
				.andExpect(jsonPath("$.code").value(400));

			verify(videoService, never()).abortMultipartUpload(any());
		}

		@Test
		@WithMockUser
		@DisplayName("s3Key로 레코드 없음 → 404")
		void abort_recordNotFound() throws Exception {
			doThrow(new BusinessException(ErrorCode.TOTAL_ANALYSIS_NOT_FOUND))
				.when(videoService).abortMultipartUpload(any());

			String body = objectMapper.writeValueAsString(Map.of(
				"upload_id", "2~MockUploadId",
				"object_key", TOTAL_ID + "/serve.mp4",
				"bucket", "total"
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
		@WithMockUser
		@DisplayName("S3 중단 실패 → 500")
		void abort_s3Failed() throws Exception {
			doThrow(new BusinessException(ErrorCode.S3_PRESIGN_FAILED))
				.when(videoService).abortMultipartUpload(any());

			String body = objectMapper.writeValueAsString(Map.of(
				"upload_id", "2~MockUploadId",
				"object_key", TOTAL_ID + "/serve.mp4",
				"bucket", "total"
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

}