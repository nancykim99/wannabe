package com.ssafy.wannabe.domain.video.service;

import com.ssafy.wannabe.domain.video.dto.request.VideoUploadRequest;
import com.ssafy.wannabe.domain.video.dto.response.VideoUploadResponse;

import java.util.UUID;

public interface VideoService {

    VideoUploadResponse createUploadPresignedUrl(UUID userId, VideoUploadRequest request);
}
