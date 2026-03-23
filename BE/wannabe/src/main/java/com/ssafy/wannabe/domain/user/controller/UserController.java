package com.ssafy.wannabe.domain.user.controller;

import java.util.UUID;

import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import com.ssafy.wannabe.domain.user.dto.response.UserMeResponse;
import com.ssafy.wannabe.domain.user.service.UserService;

import lombok.RequiredArgsConstructor;

@RestController
@RequestMapping("/users")
@RequiredArgsConstructor
public class UserController {

    private final UserService userService;

    @GetMapping("/me")
    public ResponseEntity<UserMeResponse> getMe(
            @RequestHeader("X-User-Id") String userId
    ) {
        UserMeResponse response = userService.getMe(UUID.fromString(userId));
        return ResponseEntity.ok(response);
    }
}
