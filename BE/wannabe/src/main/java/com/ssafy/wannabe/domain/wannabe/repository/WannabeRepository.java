package com.ssafy.wannabe.domain.wannabe.repository;

import java.util.List;
import java.util.UUID;

import org.springframework.data.jpa.repository.JpaRepository;

import com.ssafy.wannabe.domain.wannabe.entity.Wannabe;

public interface WannabeRepository extends JpaRepository<Wannabe, UUID> {

	List<Wannabe> findAllByOrderByNameAsc();

}
