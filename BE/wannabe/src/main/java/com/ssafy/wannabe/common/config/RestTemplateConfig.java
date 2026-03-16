package com.ssafy.wannabe.common.config;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.web.client.RestTemplate;

/**
 * RestTemplate Bean 설정.
 *
 * <p>AI 서버 동기 호출 ({@link com.ssafy.wannabe.common.client.AiClientImpl}) 에서 사용합니다.
 * 추후 타임아웃 설정이 필요하면 {@code SimpleClientHttpRequestFactory} 를 통해 주입하세요.</p>
 */
@Configuration
public class RestTemplateConfig {

    @Bean
    public RestTemplate restTemplate() {
        return new RestTemplate();
    }
}
