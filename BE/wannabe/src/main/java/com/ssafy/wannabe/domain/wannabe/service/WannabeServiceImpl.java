package com.ssafy.wannabe.domain.wannabe.service;

import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import lombok.RequiredArgsConstructor;

@Service
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class WannabeServiceImpl implements WannabeService {

}
