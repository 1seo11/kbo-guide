package com.daelim.kbo.member;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;

@Component
public class AdminSignupTokenVerifier {
    private final byte[] expected;
    public AdminSignupTokenVerifier(@Value("${kbo.security.admin-signup-token:}") String expected){
        this.expected=expected.getBytes(StandardCharsets.UTF_8);
    }
    public void verify(String provided){
        if(expected.length<32 || provided==null || !MessageDigest.isEqual(expected,provided.getBytes(StandardCharsets.UTF_8)))
            throw new AdminSignupDeniedException();
    }
}
