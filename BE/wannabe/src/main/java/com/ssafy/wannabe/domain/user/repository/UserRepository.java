package com.ssafy.wannabe.domain.user.repository;

import java.util.UUID;

import org.springframework.data.jpa.repository.JpaRepository;

import com.ssafy.wannabe.domain.user.entity.User;

public interface UserRepository extends JpaRepository<User, UUID> {

}
