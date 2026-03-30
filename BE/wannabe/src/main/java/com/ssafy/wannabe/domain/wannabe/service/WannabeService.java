package com.ssafy.wannabe.domain.wannabe.service;

import java.util.List;
import java.util.UUID;

import com.ssafy.wannabe.domain.wannabe.dto.response.WannabeListItemResponse;

public interface WannabeService {

	List<WannabeListItemResponse> getWannabes(UUID userId);

}
