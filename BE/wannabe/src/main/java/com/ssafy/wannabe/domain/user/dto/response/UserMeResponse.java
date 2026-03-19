package com.ssafy.wannabe.domain.user.dto.response;

import java.time.LocalDateTime;
import java.util.UUID;

import com.ssafy.wannabe.domain.user.entity.User;
import com.ssafy.wannabe.domain.user.entity.enums.OAuthProvider;
import com.ssafy.wannabe.domain.user.entity.enums.Role;

public record UserMeResponse(

        UUID id,

        String email,

        String nickname,

        OAuthProvider provider,

        Role role,

        LocalDateTime createdAt

) {

    public static UserMeResponse from(User user) {
        return new UserMeResponse(
                user.getId(),
                user.getEmail(),
                user.getNickname(),
                user.getProvider(),
                user.getRole(),
                user.getCreatedAt()
        );
    }
}
