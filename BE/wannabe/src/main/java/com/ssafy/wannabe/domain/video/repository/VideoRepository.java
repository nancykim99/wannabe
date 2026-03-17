package com.ssafy.wannabe.domain.video.repository;

import java.util.UUID;

import org.springframework.data.jpa.repository.JpaRepository;

import com.ssafy.wannabe.domain.video.entity.Video;

public interface VideoRepository extends JpaRepository<Video, UUID> {

}
