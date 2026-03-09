package com.ssafy.wannabe.domain.user.controller;

import com.ssafy.wannabe.common.response.ApiResponse;
import com.ssafy.wannabe.domain.user.dto.request.RegisterUserRequest;
import com.ssafy.wannabe.domain.user.dto.response.RegisterUserResponse;
import com.ssafy.wannabe.domain.user.service.UserService;
import com.ssafy.wannabe.domain.user.service.UserService.RegisterResult;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequiredArgsConstructor
@RequestMapping("/users")
public class UserController {

    private final UserService userService;

    @PostMapping
    public ResponseEntity<ApiResponse<RegisterUserResponse>> register(
            @Valid @RequestBody RegisterUserRequest request) {

        RegisterResult result = userService.register(request);

        if (result.httpStatus() == HttpStatus.CREATED) {
            return ResponseEntity.status(HttpStatus.CREATED)
                    .body(ApiResponse.created(result.response()));
        }
        return ResponseEntity.ok(ApiResponse.ok(result.response()));
    }
}
