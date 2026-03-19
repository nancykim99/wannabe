package com.ssafy.wannabe.domain.auth.dto.response;

public record AccessTokenResponse(

        String accessToken,

        String refreshToken,

        long expiresIn

) {
}
