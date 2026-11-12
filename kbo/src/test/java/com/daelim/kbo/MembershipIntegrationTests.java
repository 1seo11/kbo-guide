package com.daelim.kbo;

import com.daelim.kbo.member.*;
import com.daelim.kbo.favorite.*;
import com.daelim.kbo.ingestion.CsvImportService;
import java.nio.file.Path;
import java.util.UUID;
import org.junit.jupiter.api.*;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.mock.web.MockHttpSession;
import org.springframework.test.web.servlet.*;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.web.context.WebApplicationContext;
import static org.assertj.core.api.Assertions.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;
import static org.springframework.security.test.web.servlet.setup.SecurityMockMvcConfigurers.springSecurity;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.*;

@SpringBootTest(properties={"kbo.security.admin-signup-token=integration-test-only-admin-token-2025", "spring.datasource.url=jdbc:h2:mem:membership-test;DB_CLOSE_DELAY=-1"})
class MembershipIntegrationTests {
    static final String TOKEN="integration-test-only-admin-token-2025";
    static final String PASSWORD="safe-password-123";
    @Autowired WebApplicationContext context;
    @Autowired MemberRepository members;
    @Autowired FavoriteRepository favorites;
    @Autowired CsvImportService importer;
    @Autowired AdminController adminController;
    MockMvc mvc;
    String username;
    @BeforeEach void setup() throws Exception {
        mvc=MockMvcBuilders.webAppContextSetup(context).apply(springSecurity()).build();
        username="fan_"+UUID.randomUUID().toString().substring(0,8);
        importer.importFile(Path.of("seed/kbo_ppi_2025.csv"),2025);
    }
    String signupBody(){return "{\"username\":\""+username+"\",\"password\":\""+PASSWORD+"\",\"nickname\":\"팬\",\"email\":\"fan@example.com\",\"preferredTeam\":\"LG\"}";}
    void signup() throws Exception {mvc.perform(post("/api/v1/auth/signup").with(csrf()).contentType("application/json").content(signupBody())).andExpect(status().isCreated());}
    MockHttpSession login(String password) throws Exception {
        var result=mvc.perform(post("/api/v1/auth/login").with(csrf()).contentType("application/json")
            .content("{\"username\":\""+username+"\",\"password\":\""+password+"\"}"))
            .andExpect(status().isOk()).andReturn();
        return (MockHttpSession)result.getRequest().getSession(false);
    }
    @Test void normalSignupCannotGrantAdminRole() throws Exception {
        mvc.perform(post("/api/v1/auth/signup").with(csrf()).contentType("application/json")
            .content(signupBody().replace("\"preferredTeam\":\"LG\"","\"preferredTeam\":\"LG\",\"role\":\"ADMIN\"")))
            .andExpect(status().isCreated()).andExpect(jsonPath("$.role").value("USER"));
        var session=login(PASSWORD);
        mvc.perform(get("/api/v1/admin/members").session(session)).andExpect(status().isForbidden());
        mvc.perform(get("/api/v1/me").session(session)).andExpect(status().isOk()).andExpect(jsonPath("$.preferredTeam").value("LG"));
        var entity=members.findByUsername(username).orElseThrow();assertThat(entity.getPasswordHash()).isNotEqualTo(PASSWORD);
        // Confirms @Role itself protects calls, independently of the URL rule.
        assertThatThrownBy(()->adminController.list(0,20)).isInstanceOf(org.springframework.security.core.AuthenticationException.class);
    }
    @Test void adminSignupValidatesTokenAndGrantsBothCapabilities() throws Exception {
        String body="{\"member\":"+signupBody()+",\"token\":\"wrong-token\"}";
        mvc.perform(post("/api/v1/auth/admin/signup").with(csrf()).contentType("application/json").content(body)).andExpect(status().isForbidden());
        assertThat(members.existsByUsername(username)).isFalse();
        mvc.perform(post("/api/v1/auth/admin/signup").with(csrf()).contentType("application/json").content(body.replace("wrong-token",TOKEN)))
            .andExpect(status().isCreated()).andExpect(jsonPath("$.role").value("ADMIN"));
        var session=login(PASSWORD);
        mvc.perform(get("/api/v1/admin/members").session(session)).andExpect(status().isOk()).andExpect(jsonPath("$.content[0].passwordHash").doesNotExist());
        mvc.perform(get("/api/v1/me").session(session)).andExpect(status().isOk());
        mvc.perform(get("/api/v1/admin/members")).andExpect(status().isUnauthorized());
    }
    @Test void preferencesSupportUpdateClearAndValidation() throws Exception {
        signup();var session=login(PASSWORD);
        mvc.perform(put("/api/v1/me/preferred-team").session(session).with(csrf()).contentType("application/json").content("{\"team\":\"KIA\"}"))
            .andExpect(status().isOk()).andExpect(jsonPath("$.preferredTeam").value("KIA"));
        mvc.perform(put("/api/v1/me/preferred-team").session(session).with(csrf()).contentType("application/json").content("{\"team\":\"UNKNOWN\"}"))
            .andExpect(status().isBadRequest());
        mvc.perform(delete("/api/v1/me/preferred-team").session(session).with(csrf())).andExpect(status().isOk()).andExpect(jsonPath("$.preferredTeam").doesNotExist());
        mvc.perform(get("/api/v1/teams")).andExpect(status().isOk()).andExpect(jsonPath("$.length()").value(10));
    }
    @Test void passwordChangeRevokesOtherSessions() throws Exception {
        signup();var first=login(PASSWORD);var second=login(PASSWORD);
        mvc.perform(put("/api/v1/me/password").session(first).with(csrf()).contentType("application/json")
            .content("{\"currentPassword\":\""+PASSWORD+"\",\"newPassword\":\"changed-password-123\"}"))
            .andExpect(status().isNoContent());
        assertThat(first.isInvalid()).isTrue();
        mvc.perform(get("/api/v1/me").session(second)).andExpect(status().isUnauthorized());
        assertThat(second.isInvalid()).isTrue();login("changed-password-123");
    }
    @Test void withdrawalRequiresPasswordDeletesFavoritesAndRevokesOldIdentity() throws Exception {
        signup();var first=login(PASSWORD);var second=login(PASSWORD);var memberId=members.findByUsername(username).orElseThrow().getId();
        mvc.perform(put("/api/v1/me/favorites/1").session(first).with(csrf())).andExpect(status().isNoContent());
        mvc.perform(delete("/api/v1/me").session(first).with(csrf()).contentType("application/json").content("{\"password\":\"wrong-password\"}"))
            .andExpect(status().isBadRequest());assertThat(members.existsByUsername(username)).isTrue();
        mvc.perform(delete("/api/v1/me").session(first).contentType("application/json").content("{\"password\":\""+PASSWORD+"\"}"))
            .andExpect(status().isForbidden());
        mvc.perform(delete("/api/v1/me").session(first).with(csrf()).contentType("application/json").content("{\"password\":\""+PASSWORD+"\"}"))
            .andExpect(status().isNoContent());
        assertThat(members.existsByUsername(username)).isFalse();assertThat(favorites.findByMemberIdOrderByIdAsc(memberId)).isEmpty();
        signup();assertThat(members.findByUsername(username).orElseThrow().getId()).isNotEqualTo(memberId);
        mvc.perform(get("/api/v1/me").session(second)).andExpect(status().isUnauthorized());
    }
    @Test void missingOrShortAdminTokenDisablesSignup(){
        assertThatThrownBy(()->new AdminSignupTokenVerifier("").verify(TOKEN)).isInstanceOf(org.springframework.security.access.AccessDeniedException.class);
        assertThatThrownBy(()->new AdminSignupTokenVerifier("short").verify("short")).isInstanceOf(org.springframework.security.access.AccessDeniedException.class);
    }
    @Test void logoutInvalidatesSession() throws Exception {
        signup();var session=login(PASSWORD);
        mvc.perform(post("/api/v1/auth/logout").session(session).with(csrf())).andExpect(status().isNoContent());
        assertThat(session.isInvalid()).isTrue();mvc.perform(get("/api/v1/me")).andExpect(status().isUnauthorized());
    }
}
