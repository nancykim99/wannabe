package com.ssafy.wannabe.domain.user.repository;

import java.util.Optional;
import java.util.UUID;

import org.springframework.data.jpa.repository.JpaRepository;

import com.ssafy.wannabe.domain.user.entity.User;
import com.ssafy.wannabe.domain.user.entity.enums.OAuthProvider;

public interface UserRepository extends JpaRepository<User, UUID> {

	Optional<User> findByProviderAndProviderId(OAuthProvider provider, String providerId);

}
