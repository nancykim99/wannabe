package com.ssafy.wannabe.domain.user.service;

import com.ssafy.wannabe.domain.user.dto.response.GoogleUserInfo;
import com.ssafy.wannabe.domain.user.entity.User;
import com.ssafy.wannabe.domain.user.entity.enums.OAuthProvider;

public interface UserService {

    User findOrCreateUser(OAuthProvider provider, GoogleUserInfo userInfo);

}
