package com.ssafy.wannabe.domain.auth.service;

import com.ssafy.wannabe.domain.auth.dto.request.OAuthLoginRequest;
import com.ssafy.wannabe.domain.auth.dto.response.TokenResponse;

public interface AuthService {

    TokenResponse login(String provider, OAuthLoginRequest request);

}
