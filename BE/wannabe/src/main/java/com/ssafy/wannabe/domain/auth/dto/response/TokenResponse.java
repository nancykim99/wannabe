package com.ssafy.wannabe.domain.auth.dto.response;

import java.util.UUID;

public record TokenResponse(

        UUID userId,

        String accessToken,

        String refreshToken

) {
}
