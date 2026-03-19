package com.ssafy.wannabe.domain.wannabe.controller;

import java.util.List;
import java.util.UUID;

import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import com.ssafy.wannabe.common.exception.BusinessException;
import com.ssafy.wannabe.common.exception.ErrorCode;
import com.ssafy.wannabe.common.response.ApiResponse;
import com.ssafy.wannabe.domain.wannabe.dto.response.WannabeListItemResponse;
import com.ssafy.wannabe.domain.wannabe.service.WannabeService;

import lombok.RequiredArgsConstructor;

@RestController
@RequiredArgsConstructor
@RequestMapping("/wannabes")
public class WannabeController {

	private final WannabeService wannabeService;

	@GetMapping
	public ResponseEntity<ApiResponse<List<WannabeListItemResponse>>> getWannabes(
		@RequestHeader("X-User-Id") String xUserId
	) {
		UUID userId = parseUserId(xUserId);
		List<WannabeListItemResponse> response = wannabeService.getWannabes(userId);
		return ResponseEntity.ok(ApiResponse.ok("워너비 목록 조회 성공", response));
	}

	private UUID parseUserId(String xUserId) {
		try {
			return UUID.fromString(xUserId);
		} catch (IllegalArgumentException e) {
			throw new BusinessException(ErrorCode.INVALID_INPUT);
		}
	}
}
