package com.ssafy.wannabe.domain.user.dto.response;

import com.fasterxml.jackson.annotation.JsonProperty;

public record GoogleUserInfo(

        @JsonProperty("sub")
        String providerId,

        @JsonProperty("email")
        String email,

        @JsonProperty("name")
        String nickname
) {
}
