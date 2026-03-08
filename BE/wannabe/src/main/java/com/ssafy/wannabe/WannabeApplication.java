package com.ssafy.wannabe;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.data.jpa.repository.config.EnableJpaAuditing;

@SpringBootApplication
@EnableJpaAuditing
public class WannabeApplication {
	public static void main(String[] args) {
		SpringApplication.run(WannabeApplication.class, args);
	}
}