package com.ssafy.wannabe.domain.user.service;

import com.ssafy.wannabe.domain.user.dto.request.RegisterUserRequest;
import com.ssafy.wannabe.domain.user.dto.response.RegisterUserResponse;
import org.springframework.http.HttpStatus;

public interface UserService {

    RegisterResult register(RegisterUserRequest request);

    record RegisterResult(RegisterUserResponse response, HttpStatus httpStatus) {}
}
