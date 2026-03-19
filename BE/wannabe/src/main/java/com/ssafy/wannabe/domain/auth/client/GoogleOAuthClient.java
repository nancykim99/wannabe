package com.ssafy.wannabe.domain.auth.client;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatusCode;
import org.springframework.stereotype.Component;
import org.springframework.util.LinkedMultiValueMap;
import org.springframework.util.MultiValueMap;
import org.springframework.web.client.RestClient;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.ssafy.wannabe.common.exception.BusinessException;
import com.ssafy.wannabe.common.exception.ErrorCode;
import com.ssafy.wannabe.domain.auth.dto.response.GoogleErrorResponse;
import com.ssafy.wannabe.domain.auth.dto.response.GoogleTokenResponse;
import com.ssafy.wannabe.domain.user.dto.response.GoogleUserInfo;

import lombok.extern.slf4j.Slf4j;

@Slf4j
@Component
public class GoogleOAuthClient {

    private static final String TOKEN_URL = "https://oauth2.googleapis.com/token";
    private static final String USERINFO_URL = "https://www.googleapis.com/oauth2/v3/userinfo";

    @Value("${oauth.google.client-id}")
    private String clientId;

    @Value("${oauth.google.client-secret}")
    private String clientSecret;

    @Value("${oauth.google.redirect-uri}")
    private String redirectUri;

    private final RestClient restClient;
    private final ObjectMapper objectMapper;

    public GoogleOAuthClient(ObjectMapper objectMapper) {
        this.restClient = RestClient.create();
        this.objectMapper = objectMapper;
    }

    public GoogleUserInfo getUserInfo(String code) {
        String accessToken = getAccessToken(code);
        return fetchUserInfo(accessToken);
    }

    private String getAccessToken(String code) {
        MultiValueMap<String, String> params = new LinkedMultiValueMap<>();
        params.add("code", code);
        params.add("client_id", clientId);
        params.add("client_secret", clientSecret);
        params.add("redirect_uri", redirectUri);
        params.add("grant_type", "authorization_code");

        GoogleTokenResponse response = restClient.post()
                .uri(TOKEN_URL)
                .body(params)
                .retrieve()
                .onStatus(HttpStatusCode::isError, (request, res) -> {
                    try {
                        GoogleErrorResponse errorBody = objectMapper.readValue(
                                res.getBody(), GoogleErrorResponse.class);
                        log.warn("[Google OAuth Error] error={}, description={}",
                                errorBody.error(), errorBody.errorDescription());
                    } catch (Exception ignored) {
                        log.warn("[Google OAuth Error] 에러 응답 파싱 실패");
                    }
                    throw new BusinessException(ErrorCode.INVALID_OAUTH_CODE);
                })
                .body(GoogleTokenResponse.class);

        if (response == null || response.accessToken() == null) {
            throw new BusinessException(ErrorCode.INVALID_OAUTH_CODE);
        }
        return response.accessToken();
    }

    private GoogleUserInfo fetchUserInfo(String accessToken) {
        return restClient.get()
                .uri(USERINFO_URL)
                .header("Authorization", "Bearer " + accessToken)
                .retrieve()
                .body(GoogleUserInfo.class);
    }
}
