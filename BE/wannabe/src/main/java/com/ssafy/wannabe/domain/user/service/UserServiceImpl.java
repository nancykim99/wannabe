package com.ssafy.wannabe.domain.user.service;

import java.util.UUID;

import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.ssafy.wannabe.domain.user.dto.response.GoogleUserInfo;
import com.ssafy.wannabe.domain.user.entity.User;
import com.ssafy.wannabe.domain.user.entity.enums.OAuthProvider;
import com.ssafy.wannabe.domain.user.repository.UserRepository;

import lombok.RequiredArgsConstructor;

@Service
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class UserServiceImpl implements UserService {

    private final UserRepository userRepository;

    @Override
    @Transactional
    public User findOrCreateUser(OAuthProvider provider, GoogleUserInfo userInfo) {
        return userRepository.findByProviderAndProviderId(provider, userInfo.providerId())
                .orElseGet(() -> {
                    User newUser = User.builder()
                            .id(UUID.randomUUID())
                            .provider(provider)
                            .providerId(userInfo.providerId())
                            .email(userInfo.email())
                            .nickname(userInfo.nickname())
                            .build();
                    return userRepository.save(newUser);
                });
    }
}
