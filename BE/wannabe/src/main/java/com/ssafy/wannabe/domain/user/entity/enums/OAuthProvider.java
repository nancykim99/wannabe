package com.ssafy.wannabe.domain.user.entity.enums;

public enum OAuthProvider {

    GOOGLE;

    public static OAuthProvider from(String value) {
        try {
            return OAuthProvider.valueOf(value.toUpperCase());
        } catch (IllegalArgumentException e) {
            throw new IllegalArgumentException("지원하지 않는 OAuth provider입니다: " + value);
        }
    }
}
