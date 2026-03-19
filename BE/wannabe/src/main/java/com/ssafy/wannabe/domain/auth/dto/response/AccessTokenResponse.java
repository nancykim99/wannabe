package com.ssafy.wannabe.domain.auth.dto.response;

public record AccessTokenResponse(

        String accessToken,

        long expiresIn

) {
}
