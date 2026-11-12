package com.daelim.kbo.member;
public class AdminSignupDeniedException extends org.springframework.security.access.AccessDeniedException {
    public AdminSignupDeniedException(){super("관리자 가입이 허용되지 않습니다.");}
}
