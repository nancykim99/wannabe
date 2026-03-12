package com.ssafy.wannabe.domain.video.service;

import com.ssafy.wannabe.domain.video.dto.request.VideoUploadAiRequest;
import com.ssafy.wannabe.domain.video.dto.request.VideoUploadFeRequest;
import com.ssafy.wannabe.domain.video.dto.request.VideoUploadRequest;
import com.ssafy.wannabe.domain.video.dto.response.VideoDownloadResponse;
import com.ssafy.wannabe.domain.video.dto.response.VideoUploadAiResponse;
import com.ssafy.wannabe.domain.video.dto.response.VideoUploadFeResponse;
import com.ssafy.wannabe.domain.video.dto.response.VideoUploadResponse;

import java.util.UUID;

public interface VideoService {

    VideoUploadResponse createUploadPresignedUrl(UUID userId, VideoUploadRequest request);

    VideoUploadFeResponse createFeUploadPresignedUrl(UUID userId, VideoUploadFeRequest request);

    VideoUploadAiResponse createAiUploadPresignedUrl(VideoUploadAiRequest request);

    VideoDownloadResponse getDownloadPresignedUrl(UUID videoId);
}
