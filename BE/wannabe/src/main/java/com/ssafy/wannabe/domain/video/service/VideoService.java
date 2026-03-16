package com.ssafy.wannabe.domain.video.service;

import com.ssafy.wannabe.domain.video.dto.request.VideoUploadAiRequest;
import com.ssafy.wannabe.domain.video.dto.request.VideoUploadCompleteRequest;
import com.ssafy.wannabe.domain.video.dto.request.VideoUploadFeRequest;
import com.ssafy.wannabe.domain.video.dto.response.VideoDownloadResponse;
import com.ssafy.wannabe.domain.video.dto.response.VideoUploadCompleteResponse;
import com.ssafy.wannabe.domain.video.dto.response.VideoUploadResponse;

import java.util.UUID;

public interface VideoService {

    VideoUploadResponse createFeUploadPresignedUrl(UUID userId, VideoUploadFeRequest request);

    VideoUploadResponse createAiUploadPresignedUrl(VideoUploadAiRequest request);

    VideoDownloadResponse getDownloadPresignedUrl(UUID videoId, UUID userId, String aiKey);

    /**
     * FE / AI 공통 업로드 완료 통보.
     *
     * <p>upload_type 으로 대상 테이블을 결정하고, MinIO 파일 실재 확인 후 상태를 전이한다.
     * 이후 AI 에 분석 시작을 동기 호출하여 응답을 반환한다.</p>
     *
     * @param userId    FE 요청 시 X-User-Id 헤더값 (AI 요청 시 null)
     * @param request   s3_key, upload_type
     * @return 분석 ID, upload_type, 최종 status
     */
    VideoUploadCompleteResponse notifyUploadComplete(UUID userId, VideoUploadCompleteRequest request);

}
