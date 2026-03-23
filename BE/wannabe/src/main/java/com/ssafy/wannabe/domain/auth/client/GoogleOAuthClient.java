package com.ssafy.wannabe.domain.auth.client;

import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;

import com.ssafy.wannabe.common.exception.BusinessException;
import com.ssafy.wannabe.common.exception.ErrorCode;
import com.ssafy.wannabe.domain.user.dto.response.GoogleUserInfo;

import lombok.extern.slf4j.Slf4j;

@Slf4j
@Component
public class GoogleOAuthClient {

    // idToken 검증 및 유저 정보 조회 엔드포인트
    private static final String TOKEN_INFO_URL = "https://oauth2.googleapis.com/tokeninfo";

    private final RestClient restClient;

    public GoogleOAuthClient() {
        this.restClient = RestClient.create();
    }

    // idToken을 Google에 전달해서 유저 정보 가져오기
    public GoogleUserInfo getUserInfo(String idToken) {
        try {
            // Google tokeninfo 엔드포인트로 idToken 검증 + 유저 정보 조회
            GoogleTokenInfo tokenInfo = restClient.get()
                    .uri(TOKEN_INFO_URL + "?id_token=" + idToken)
                    .retrieve()
                    .body(GoogleTokenInfo.class);

            if (tokenInfo == null || tokenInfo.email() == null) {
                throw new BusinessException(ErrorCode.INVALID_OAUTH_CODE);
            }

            log.info("[Google OAuth] 유저 정보 조회 성공: {}", tokenInfo.email());

            return new GoogleUserInfo(tokenInfo.sub(), tokenInfo.email(), tokenInfo.name());

        } catch (BusinessException e) {
            throw e;
        } catch (Exception e) {
            log.warn("[Google OAuth Error] idToken 검증 실패: {}", e.getMessage());
            throw new BusinessException(ErrorCode.INVALID_OAUTH_CODE);
        }
    }

    // Google tokeninfo 응답 구조
    private record GoogleTokenInfo(
            String sub,      // 구글 고유 유저 ID
            String email,
            String name,
            String picture
    ) {}
}
