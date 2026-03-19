package com.ssafy.wannabe.domain.auth.dto.response;

import com.fasterxml.jackson.annotation.JsonProperty;

public record GoogleErrorResponse(

        @JsonProperty("error")             // 구글 에러 코드 (예: "invalid_grant", "invalid_client")
        String error,

        @JsonProperty("error_description") // 에러 상세 설명 (예: "Code was already redeemed.")
        String errorDescription

) {}
