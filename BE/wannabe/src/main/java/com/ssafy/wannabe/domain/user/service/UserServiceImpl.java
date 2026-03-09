package com.ssafy.wannabe.domain.user.service;

import com.ssafy.wannabe.domain.user.dto.request.RegisterUserRequest;
import com.ssafy.wannabe.domain.user.dto.response.RegisterUserResponse;
import com.ssafy.wannabe.domain.user.entity.User;
import com.ssafy.wannabe.domain.user.repository.UserRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class UserServiceImpl implements UserService {

    private final UserRepository userRepository;

    @Override
    @Transactional
    public RegisterResult register(RegisterUserRequest request) {
        return userRepository.findById(request.userId())
                .map(user -> new RegisterResult(RegisterUserResponse.from(user), HttpStatus.OK))
                .orElseGet(() -> {
                    User newUser = User.builder()
                            .id(request.userId())
                            .build();
                    User saved = userRepository.save(newUser);
                    return new RegisterResult(RegisterUserResponse.from(saved), HttpStatus.CREATED);
                });
    }
}
