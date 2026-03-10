package com.ssafy.wannabe.domain.user.dto.request;

import com.fasterxml.jackson.annotation.JsonProperty;
import jakarta.validation.constraints.NotNull;

import java.util.UUID;

public record RegisterUserRequest(
        @NotNull(message = "user_id는 필수입니다")
        @JsonProperty("user_id")
        UUID userId
) {}
