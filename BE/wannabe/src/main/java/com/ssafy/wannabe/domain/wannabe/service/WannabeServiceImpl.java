package com.ssafy.wannabe.domain.wannabe.service;

import java.util.List;
import java.util.UUID;

import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.ssafy.wannabe.common.exception.BusinessException;
import com.ssafy.wannabe.common.exception.ErrorCode;
import com.ssafy.wannabe.domain.user.repository.UserRepository;
import com.ssafy.wannabe.domain.wannabe.dto.response.WannabeListItemResponse;
import com.ssafy.wannabe.domain.wannabe.repository.WannabeRepository;

import lombok.RequiredArgsConstructor;

@Service
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class WannabeServiceImpl implements WannabeService {

	private final UserRepository userRepository;
	private final WannabeRepository wannabeRepository;

	@Override
	public List<WannabeListItemResponse> getWannabes(UUID userId) {
		userRepository.findById(userId)
			.orElseThrow(() -> new BusinessException(ErrorCode.USER_NOT_FOUND));

		return wannabeRepository.findAllByOrderByNameAsc().stream()
			.map(WannabeListItemResponse::from)
			.toList();
	}
}
