package com.ssafy.wannabe.common.config;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import software.amazon.awssdk.auth.credentials.AwsBasicCredentials;
import software.amazon.awssdk.auth.credentials.StaticCredentialsProvider;
import software.amazon.awssdk.http.urlconnection.UrlConnectionHttpClient;
import software.amazon.awssdk.regions.Region;
import software.amazon.awssdk.services.s3.S3Client;
import software.amazon.awssdk.services.s3.S3Configuration;
import software.amazon.awssdk.services.s3.presigner.S3Presigner;

import java.net.URI;

/**
 * AWS SDK v2 기반 MinIO S3 설정
 *
 * ─────────────────────────────────────────────────────────────
 * [FE에서 MinIO로 직접 PUT 업로드 시 CORS 설정 필요]
 *
 * MinIO 콘솔(http://localhost:9001) 또는 mc CLI로 아래 CORS 정책을 적용해야 합니다.
 *
 * mc CLI 예시:
 *   mc alias set local http://localhost:9000 minioadmin minioadmin
 *   mc admin config set local api cors_allow_origin="http://localhost:3000"
 *
 * 또는 MinIO 콘솔 > 버킷 > videos > Summary > CORS 탭에서
 * 아래 JSON 등록:
 * [
 *   {
 *     "AllowedOrigins": ["http://localhost:3000"],
 *     "AllowedMethods": ["PUT", "GET"],
 *     "AllowedHeaders": ["*"],
 *     "ExposeHeaders": ["ETag"],
 *     "MaxAgeSeconds": 3000
 *   }
 * ]
 *
 * 주의사항:
 *   - Presigned URL에는 Content-Type이 서명에 포함되므로
 *     FE의 PUT 요청 헤더에 반드시 Content-Type: video/mp4 를 명시해야 합니다.
 *   - Presigned URL에 서명된 헤더 외의 헤더(Authorization 등)를 추가하면 403 오류가 발생합니다.
 * ─────────────────────────────────────────────────────────────
 */
@Configuration
public class S3Config {

    @Value("${cloud.aws.s3.endpoint}")
    private String endpoint;

    @Value("${cloud.aws.s3.public-endpoint:${cloud.aws.s3.endpoint}}")
    private String publicEndpoint;

    @Value("${cloud.aws.credentials.access-key}")
    private String accessKey;

    @Value("${cloud.aws.credentials.secret-key}")
    private String secretKey;

    @Value("${cloud.aws.region.static}")
    private String region;

    @Bean
    public S3Presigner s3Presigner() {
        return S3Presigner.builder()
                .endpointOverride(URI.create(publicEndpoint))
                .credentialsProvider(StaticCredentialsProvider.create(
                        AwsBasicCredentials.create(accessKey, secretKey)
                ))
                .region(Region.of(region))
                .serviceConfiguration(S3Configuration.builder()
                        .pathStyleAccessEnabled(true)   // MinIO는 path-style 필수
                        .build())
                // S3Presigner.Builder는 httpClient 주입 API 미제공.
                // build.gradle에서 apache-client를 제외했으므로 url-connection-client만 사용됨.
                .build();
    }

    @Bean
    public S3Client s3Client() {
        return S3Client.builder()
                .endpointOverride(URI.create(endpoint))
                .credentialsProvider(StaticCredentialsProvider.create(
                        AwsBasicCredentials.create(accessKey, secretKey)
                ))
                .region(Region.of(region))
                .serviceConfiguration(S3Configuration.builder()
                        .pathStyleAccessEnabled(true)   // MinIO는 path-style 필수
                        .build())
                .httpClientBuilder(UrlConnectionHttpClient.builder())   // HTTP 구현체 명시
                .build();
    }
}
