package com.ssafy.wannabe.common.exception;

import org.springframework.http.HttpStatus;

import lombok.AllArgsConstructor;
import lombok.Getter;

@Getter
@AllArgsConstructor
public enum ErrorCode {

	// 공통
	INVALID_INPUT("INVALID_INPUT", "잘못된 입력입니다", HttpStatus.BAD_REQUEST),

	// 유저
	USER_NOT_FOUND("USER_NOT_FOUND", "유저를 찾을 수 없습니다", HttpStatus.NOT_FOUND),
	DUPLICATE_EMAIL("DUPLICATE_EMAIL", "이미 사용 중인 이메일입니다", HttpStatus.CONFLICT),

	// 분석
	ANALYSIS_NOT_FOUND("ANALYSIS_NOT_FOUND", "분석을 찾을 수 없습니다", HttpStatus.NOT_FOUND),
	ANALYSIS_FORBIDDEN("ANALYSIS_FORBIDDEN", "해당 분석에 접근 권한이 없습니다", HttpStatus.FORBIDDEN),
	ANALYSIS_ALREADY_COMPLETED("ANALYSIS_ALREADY_COMPLETED", "이미 완료된 분석입니다", HttpStatus.CONFLICT),
	ANALYSIS_RESULT_REQUIRED("ANALYSIS_RESULT_REQUIRED", "분석 성공 시 result_json 은 필수입니다", HttpStatus.BAD_REQUEST),
	SUB_ANALYSIS_NOT_FOUND("SUB_ANALYSIS_NOT_FOUND", "클립 분석을 찾을 수 없습니다", HttpStatus.NOT_FOUND),
	SUB_ANALYSIS_FORBIDDEN("SUB_ANALYSIS_FORBIDDEN", "해당 클립 분석에 접근 권한이 없습니다", HttpStatus.FORBIDDEN),
	SUB_ANALYSIS_NOT_SUCCEEDED("SUB_ANALYSIS_NOT_SUCCEEDED", "분석이 완료된 클립만 조회할 수 있습니다", HttpStatus.UNPROCESSABLE_ENTITY),
	SUB_ANALYSIS_ALREADY_COMPLETED("SUB_ANALYSIS_ALREADY_COMPLETED", "이미 완료된 클립 분석입니다", HttpStatus.CONFLICT),
	SUB_ANALYSIS_INVALID_STATE("SUB_ANALYSIS_INVALID_STATE", "클립 분석이 처리 중 상태가 아닙니다", HttpStatus.CONFLICT),
	SUB_ANALYSIS_RESULT_REQUIRED("SUB_ANALYSIS_RESULT_REQUIRED", "분석 성공 시 result_json 은 필수입니다", HttpStatus.BAD_REQUEST),

	// 인증
	UNAUTHORIZED("UNAUTHORIZED", "인증이 필요합니다", HttpStatus.UNAUTHORIZED),
	TOKEN_EXPIRED("TOKEN_EXPIRED", "토큰이 만료되었습니다", HttpStatus.UNAUTHORIZED),
	INVALID_API_KEY("INVALID_API_KEY", "유효하지 않은 API Key 입니다", HttpStatus.UNAUTHORIZED),
	INVALID_OAUTH_CODE("INVALID_OAUTH_CODE", "유효하지 않은 인증 코드입니다", HttpStatus.BAD_REQUEST),
	INVALID_REFRESH_TOKEN("INVALID_REFRESH_TOKEN", "유효하지 않은 refresh token입니다", HttpStatus.UNAUTHORIZED),
	EXPIRED_REFRESH_TOKEN("EXPIRED_REFRESH_TOKEN", "만료된 refresh token입니다. 다시 로그인해주세요", HttpStatus.UNAUTHORIZED),

	// 워너비
	WANNABE_NOT_FOUND("WANNABE_NOT_FOUND", "워너비를 찾을 수 없습니다", HttpStatus.NOT_FOUND),

	// 전체 분석
	TOTAL_ANALYSIS_NOT_FOUND("TOTAL_ANALYSIS_NOT_FOUND", "전체 분석을 찾을 수 없습니다", HttpStatus.NOT_FOUND),
	TOTAL_ANALYSIS_FORBIDDEN("TOTAL_ANALYSIS_FORBIDDEN", "해당 전체 분석에 접근 권한이 없습니다", HttpStatus.FORBIDDEN),

	// 비디오
	VIDEO_NOT_FOUND("VIDEO_NOT_FOUND", "영상을 찾을 수 없습니다", HttpStatus.NOT_FOUND),
	S3_PRESIGN_FAILED("S3_PRESIGN_FAILED", "업로드 URL 생성에 실패했습니다", HttpStatus.INTERNAL_SERVER_ERROR),

	// 업로드 완료 통보
	FILE_NOT_UPLOADED("FILE_NOT_UPLOADED", "MinIO에 파일이 존재하지 않습니다", HttpStatus.NOT_FOUND),
	UPLOAD_ALREADY_PROCESSING("UPLOAD_ALREADY_PROCESSING", "이미 분석이 진행 중이거나 완료된 항목입니다", HttpStatus.CONFLICT),

	// AI 서버 통신
	AI_SERVER_ERROR("AI_SERVER_ERROR", "AI 서버 호출에 실패했습니다", HttpStatus.BAD_GATEWAY);

	private final String code;
	private final String message;
	private final HttpStatus status;
}
