package com.ssafy.wannabe.domain.user.service;

import com.ssafy.wannabe.domain.user.dto.request.RegisterUserRequest;
import com.ssafy.wannabe.domain.user.entity.User;
import com.ssafy.wannabe.domain.user.repository.UserRepository;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.http.HttpStatus;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.util.ReflectionTestUtils;

import java.time.LocalDateTime;
import java.util.Optional;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
@ActiveProfiles("test")
class UserServiceImplTest {

    @Mock
    private UserRepository userRepository;

    @InjectMocks
    private UserServiceImpl userService;

    private static final UUID USER_ID = UUID.fromString("550e8400-e29b-41d4-a716-446655440000");

    @Test
    void register_신규사용자_등록_CREATED반환() {
        RegisterUserRequest request = new RegisterUserRequest(USER_ID);

        User savedUser = User.builder().id(USER_ID).build();
        ReflectionTestUtils.setField(savedUser, "createdAt", LocalDateTime.now());
        ReflectionTestUtils.setField(savedUser, "updatedAt", LocalDateTime.now());

        when(userRepository.findById(USER_ID)).thenReturn(Optional.empty());
        when(userRepository.save(any(User.class))).thenReturn(savedUser);

        UserService.RegisterResult result = userService.register(request);

        assertThat(result.httpStatus()).isEqualTo(HttpStatus.CREATED);
        assertThat(result.response().userId()).isEqualTo(USER_ID);
        assertThat(result.response().status()).isEqualTo("ACTIVE");
        verify(userRepository).save(any(User.class));
    }

    @Test
    void register_기존사용자_조회_OK반환() {
        RegisterUserRequest request = new RegisterUserRequest(USER_ID);

        User existingUser = User.builder().id(USER_ID).build();
        ReflectionTestUtils.setField(existingUser, "createdAt", LocalDateTime.now());
        ReflectionTestUtils.setField(existingUser, "updatedAt", LocalDateTime.now());

        when(userRepository.findById(USER_ID)).thenReturn(Optional.of(existingUser));

        UserService.RegisterResult result = userService.register(request);

        assertThat(result.httpStatus()).isEqualTo(HttpStatus.OK);
        assertThat(result.response().userId()).isEqualTo(USER_ID);
        verify(userRepository, never()).save(any(User.class));
    }

    @Test
    void register_userId_null_예외발생() {
        RegisterUserRequest request = new RegisterUserRequest(null);

        doThrow(IllegalArgumentException.class).when(userRepository).findById(null);

        assertThatThrownBy(() -> userService.register(request))
                .isInstanceOf(IllegalArgumentException.class);
    }
}
