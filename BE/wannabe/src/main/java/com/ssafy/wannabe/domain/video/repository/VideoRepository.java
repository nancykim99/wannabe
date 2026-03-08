package com.ssafy.wannabe.domain.video.repository;

import com.ssafy.wannabe.domain.video.entity.Video;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.UUID;

public interface VideoRepository extends JpaRepository<Video, UUID> {

}
