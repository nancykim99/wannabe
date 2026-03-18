package com.ssafy.wannabe.domain.user.repository;

import java.util.UUID;

import java.util.Optional;

import org.springframework.data.jpa.repository.JpaRepository;

import com.ssafy.wannabe.domain.user.entity.User;

public interface UserRepository extends JpaRepository<User, UUID> {

	Optional<User> findByProviderAndProviderId(String provider, String providerId);

}
