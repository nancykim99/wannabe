package com.ssafy.wannabe.common.global;

import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.http.converter.HttpMessageNotReadableException;
import org.springframework.validation.FieldError;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.MissingRequestHeaderException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.web.bind.MissingRequestHeaderException;

import com.ssafy.wannabe.common.exception.BusinessException;
import com.ssafy.wannabe.common.exception.ErrorCode;
import com.ssafy.wannabe.common.response.ApiResponse;

import lombok.extern.slf4j.Slf4j;

@Slf4j
@RestControllerAdvice
public class GlobalExceptionHandler {

	// 우리가 직접 던진 비즈니스 예외
	@ExceptionHandler(BusinessException.class)
	public ResponseEntity<ApiResponse<Object>> handleBusinessException(BusinessException e) {
		ErrorCode errorCode = e.getErrorCode();
		log.warn("[BusinessException] {} - {}", errorCode.getCode(), errorCode.getMessage());

		return ResponseEntity
			.status(errorCode.getStatus())
			.body(ApiResponse.of(errorCode.getStatus(), errorCode.getMessage(), null));
	}

	// @Valid 유효성 검사 실패
	@ExceptionHandler(MethodArgumentNotValidException.class)
	public ResponseEntity<ApiResponse<Object>> handleValidationException(MethodArgumentNotValidException e) {
		String message = e.getBindingResult().getFieldErrors().stream()
			.map(FieldError::getDefaultMessage)
			.findFirst()
			.orElse("입력값이 올바르지 않습니다");
		log.warn("[ValidationException] {}", message);

		return ResponseEntity
			.badRequest()
			.body(ApiResponse.of(HttpStatus.BAD_REQUEST, message, null));
	}

	// 필수 헤더 누락
	@ExceptionHandler(MissingRequestHeaderException.class)
	public ResponseEntity<ApiResponse<Object>> handleMissingRequestHeader(MissingRequestHeaderException e) {
		String message = "필수 헤더가 없습니다: " + e.getHeaderName();
		log.warn("[MissingRequestHeaderException] {}", message);

		return ResponseEntity
			.badRequest()
			.body(ApiResponse.of(HttpStatus.BAD_REQUEST, message, null));
	}

	// JSON 역직렬화 실패 (잘못된 enum 값 등)
	@ExceptionHandler(HttpMessageNotReadableException.class)
	public ResponseEntity<ApiResponse<Object>> handleHttpMessageNotReadable(HttpMessageNotReadableException e) {
		log.warn("[HttpMessageNotReadableException] {}", e.getMessage());

		return ResponseEntity
			.badRequest()
			.body(ApiResponse.of(HttpStatus.BAD_REQUEST, "요청 본문을 읽을 수 없습니다", null));
	}

	// 예상 못한 서버 에러
	@ExceptionHandler(Exception.class)
	public ResponseEntity<ApiResponse<Object>> handleException(Exception e) {
		log.error("[UnhandledException] {}", e.getMessage(), e);

		return ResponseEntity
			.internalServerError()
			.body(ApiResponse.of(HttpStatus.INTERNAL_SERVER_ERROR, "서버 내부 오류입니다", null));
	}

	// 필수 헤더 누락 (X-User-Id 등)
	@ExceptionHandler(MissingRequestHeaderException.class)
	public ResponseEntity<ApiResponse<Object>> handleMissingRequestHeaderException(MissingRequestHeaderException e) {
		String message = "필수 헤더가 누락되었습니다: " + e.getHeaderName();
		log.warn("[MissingRequestHeaderException] {}", message);

		return ResponseEntity
			.badRequest()
			.body(ApiResponse.of(HttpStatus.BAD_REQUEST, message, null));
	}
}