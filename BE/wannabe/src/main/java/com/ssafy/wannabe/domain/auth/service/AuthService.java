package com.ssafy.wannabe.domain.auth.service;

import com.ssafy.wannabe.domain.auth.dto.request.OAuthLoginRequest;
import com.ssafy.wannabe.domain.auth.dto.response.TokenResponse;
import com.ssafy.wannabe.domain.user.entity.enums.OAuthProvider;

public interface AuthService {

    TokenResponse login(OAuthProvider provider, OAuthLoginRequest request);

}
