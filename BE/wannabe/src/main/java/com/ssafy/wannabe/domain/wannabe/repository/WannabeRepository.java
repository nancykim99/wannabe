package com.ssafy.wannabe.domain.wannabe.repository;

import com.ssafy.wannabe.domain.wannabe.entity.Wannabe;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.UUID;

public interface WannabeRepository extends JpaRepository<Wannabe, UUID> {

}
