package com.ssafy.wannabe.domain.user.service;

import com.ssafy.wannabe.domain.user.dto.response.GoogleUserInfo;
import com.ssafy.wannabe.domain.user.entity.User;

public interface UserService {

    User findOrCreateUser(String provider, GoogleUserInfo userInfo);

}
