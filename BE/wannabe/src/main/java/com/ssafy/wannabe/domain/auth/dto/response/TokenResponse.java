package com.ssafy.wannabe.domain.auth.dto.response;

public record TokenResponse(

        String accessToken,

        String refreshToken

) {
}
