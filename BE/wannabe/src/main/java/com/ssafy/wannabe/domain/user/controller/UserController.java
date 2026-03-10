package com.ssafy.wannabe.domain.user.controller;

import com.ssafy.wannabe.common.response.ApiResponse;
import com.ssafy.wannabe.domain.user.dto.request.RegisterUserRequest;
import com.ssafy.wannabe.domain.user.dto.response.RegisterUserResponse;
import com.ssafy.wannabe.domain.user.service.UserService;
import com.ssafy.wannabe.domain.user.service.UserService.RegisterResult;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.media.Content;
import io.swagger.v3.oas.annotations.media.Schema;
import io.swagger.v3.oas.annotations.responses.ApiResponses;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@Tag(name = "User", description = "사용자 등록 및 조회 API")
@RestController
@RequiredArgsConstructor
@RequestMapping("/users")
public class UserController {

    private final UserService userService;

    @Operation(
        summary = "사용자 생성 또는 조회",
        description = """
            외부 인증 시스템에서 발급된 UUID로 사용자를 등록하거나 기존 정보를 조회합니다.

            **멱등성 보장**: 동일한 `user_id`로 반복 호출해도 중복 생성되지 않습니다.
            - 신규 사용자 → `201 Created`
            - 기존 사용자 → `200 OK`
            """
    )
    @ApiResponses({
        @io.swagger.v3.oas.annotations.responses.ApiResponse(
            responseCode = "201",
            description = "신규 사용자 생성 완료",
            content = @Content(schema = @Schema(implementation = RegisterUserResponse.class))
        ),
        @io.swagger.v3.oas.annotations.responses.ApiResponse(
            responseCode = "200",
            description = "기존 사용자 정보 반환",
            content = @Content(schema = @Schema(implementation = RegisterUserResponse.class))
        ),
        @io.swagger.v3.oas.annotations.responses.ApiResponse(
            responseCode = "400",
            description = "잘못된 요청 (user_id 누락 또는 null)",
            content = @Content(schema = @Schema(hidden = true))
        )
    })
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
