package com.ssafy.wannabe.domain.auth.dto.response;

import com.fasterxml.jackson.annotation.JsonProperty;

public record GoogleTokenResponse(

        @JsonProperty("access_token")  // 구글 JSON의 "access_token" 키 → accessToken 필드로 매핑
        String accessToken,

        @JsonProperty("token_type")    // 구글 JSON의 "token_type" 키 → tokenType 필드로 매핑 (값: "Bearer")
        String tokenType,

        @JsonProperty("expires_in")    // 구글 JSON의 "expires_in" 키 → expiresIn 필드로 매핑 (값: 3599)
        Integer expiresIn,

        @JsonProperty("scope")         // 구글 JSON의 "scope" 키 → scope 필드로 매핑 (값: "openid email profile")
        String scope

) {}
