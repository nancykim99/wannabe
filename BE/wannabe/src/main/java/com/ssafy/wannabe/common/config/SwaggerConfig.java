package com.ssafy.wannabe.common.config;

import org.springdoc.core.customizers.OperationCustomizer;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

import io.swagger.v3.oas.models.Components;
import io.swagger.v3.oas.models.OpenAPI;
import io.swagger.v3.oas.models.info.Info;
import io.swagger.v3.oas.models.security.SecurityRequirement;
import io.swagger.v3.oas.models.security.SecurityScheme;

@Configuration
public class SwaggerConfig {

	@Bean
	public OpenAPI openApi() {
		// Bearer Token 인증 스키마
		SecurityScheme bearerAuth = new SecurityScheme()
			.type(SecurityScheme.Type.HTTP)
			.scheme("bearer")
			.bearerFormat("JWT")
			.in(SecurityScheme.In.HEADER)
			.name("Authorization")
			.description("JWT Access Token을 입력하세요. (Bearer 접두사 자동 추가됨)\n\n"
				+ "토큰 획득 방법:\n"
				+ "1. `/auth/oauth2/{provider}/callback` API로 로그인\n"
				+ "2. 응답의 `accessToken` 값을 여기에 입력");

		// AI 서버용 API Key 인증 스키마
		SecurityScheme aiKeyAuth = new SecurityScheme()
			.type(SecurityScheme.Type.APIKEY)
			.in(SecurityScheme.In.HEADER)
			.name("X-AI-Key")
			.description("AI 서버 전용 API Key (AI 콜백 API에서 사용)");

		return new OpenAPI()
			.info(new Info()
				.title("Wannabe API Document")
				.description("스윙 분석 서비스 Wannabe의 REST API 명세서입니다.\n\n"
					+ "## 인증 방법\n"
					+ "- **일반 사용자**: `Authorize` 버튼 클릭 → `bearerAuth`에 Access Token 입력\n"
					+ "- **AI 서버**: `Authorize` 버튼 클릭 → `aiKeyAuth`에 API Key 입력\n\n"
					+ "## 토큰 획득\n"
					+ "1. `/auth/oauth2/GOOGLE/callback` API 호출 (Google idToken 필요)\n"
					+ "2. 응답의 `accessToken`을 Authorize에 입력\n\n"
					+ "모든 응답은 `ApiResponse<T>` 공통 형식을 따릅니다.")
				.version("v1.0.0"))
			.components(new Components()
				.addSecuritySchemes("bearerAuth", bearerAuth)
				.addSecuritySchemes("aiKeyAuth", aiKeyAuth))
			.addSecurityItem(new SecurityRequirement()
				.addList("bearerAuth")
				.addList("aiKeyAuth"));
	}

	/**
	 * 전역 Security 설정 커스터마이저
	 */
	@Bean
	public OperationCustomizer globalHeaderCustomizer() {
		return (operation, handlerMethod) -> {
			// 전역 보안 설정이 적용되므로 pass-through
			return operation;
		};
	}
}
