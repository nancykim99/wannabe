package com.ssafy.wannabe.common.exception;

import lombok.Getter;

// 비즈니스 예외의 기반 클래스
@Getter
public class BusinessException extends RuntimeException {
	private final ErrorCode errorCode;

	public BusinessException(ErrorCode errorCode) {
		super(errorCode.getMessage());
		this.errorCode = errorCode;
	}
}
