package com.ssafy.wannabe.common.config;

import io.swagger.v3.oas.models.Components;
import io.swagger.v3.oas.models.OpenAPI;
import io.swagger.v3.oas.models.info.Info;
import io.swagger.v3.oas.models.parameters.Parameter;
import io.swagger.v3.oas.models.media.StringSchema;
import io.swagger.v3.oas.models.security.SecurityScheme;
import org.springdoc.core.customizers.OperationCustomizer;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

@Configuration
public class SwaggerConfig {

    @Bean
    public OpenAPI openAPI() {
        return new OpenAPI()
                .info(new Info()
                        .title("Wannabe API Document")
                        .description("스윙 분석 서비스 Wannabe의 REST API 명세서입니다.\n\n" +
                                "- 인증이 필요한 엔드포인트는 `X-User-Id` 헤더에 UUID를 포함해야 합니다.\n" +
                                "- 모든 응답은 `ApiResponse<T>` 공통 형식을 따릅니다.")
                        .version("v1.0.0"))
                .components(new Components()
                        .addSecuritySchemes("X-User-Id",
                                new SecurityScheme()
                                        .type(SecurityScheme.Type.APIKEY)
                                        .in(SecurityScheme.In.HEADER)
                                        .name("X-User-Id")
                                        .description("사용자 UUID (인증 필요 API에서 사용)")));
    }

    /**
     * X-User-Id 헤더를 받는 엔드포인트에서 Swagger UI 입력 필드를 표시하기 위한 커스터마이저.
     * @Operation 에서 직접 @Parameter 를 선언하는 방식과 병행해 사용한다.
     */
    @Bean
    public OperationCustomizer globalHeaderCustomizer() {
        return (operation, handlerMethod) -> {
            // 공통 헤더를 전역 주입하지 않고, 컨트롤러별 @Parameter 를 사용하므로 pass-through
            return operation;
        };
    }
}
