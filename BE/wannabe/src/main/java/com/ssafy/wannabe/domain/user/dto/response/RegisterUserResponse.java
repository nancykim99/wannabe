package com.ssafy.wannabe.domain.user.dto.response;

import com.fasterxml.jackson.annotation.JsonProperty;
import com.ssafy.wannabe.domain.user.entity.User;

import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.util.UUID;

public record RegisterUserResponse(
        @JsonProperty("user_id")
        UUID userId,
        String status,
        @JsonProperty("created_at")
        OffsetDateTime createdAt,
        @JsonProperty("updated_at")
        OffsetDateTime updatedAt
) {
    public static RegisterUserResponse from(User user) {
        return new RegisterUserResponse(
                user.getId(),
                user.getStatus().name(),
                user.getCreatedAt().atOffset(ZoneOffset.UTC),
                user.getUpdatedAt().atOffset(ZoneOffset.UTC)
        );
    }
}
