package com.ssafy.wannabe.domain.user.service;

import org.springframework.http.HttpStatus;

import com.ssafy.wannabe.domain.user.dto.request.RegisterUserRequest;
import com.ssafy.wannabe.domain.user.dto.response.RegisterUserResponse;

public interface UserService {

	RegisterResult register(RegisterUserRequest request);

	record RegisterResult(RegisterUserResponse response, HttpStatus httpStatus) {
	}
}
