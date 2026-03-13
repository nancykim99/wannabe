package com.ssafy.wannabe.domain.video.service;

import com.ssafy.wannabe.domain.video.dto.request.VideoUploadAiRequest;
import com.ssafy.wannabe.domain.video.dto.request.VideoUploadFeRequest;
import com.ssafy.wannabe.domain.video.dto.response.VideoDownloadResponse;
import com.ssafy.wannabe.domain.video.dto.response.VideoUploadResponse;

import java.util.UUID;

public interface VideoService {

    VideoUploadResponse createFeUploadPresignedUrl(UUID userId, VideoUploadFeRequest request);

    VideoUploadResponse createAiUploadPresignedUrl(VideoUploadAiRequest request);

    VideoDownloadResponse getDownloadPresignedUrl(UUID videoId, UUID userId, String aiKey);
}