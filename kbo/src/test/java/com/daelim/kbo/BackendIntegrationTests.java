package com.daelim.kbo;

import com.daelim.kbo.ingestion.*;
import com.daelim.kbo.player.*;
import java.nio.file.Path;
import java.nio.file.Files;
import org.junit.jupiter.api.*;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.web.servlet.*;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.web.context.WebApplicationContext;
import org.springframework.mock.web.MockHttpSession;
import static org.assertj.core.api.Assertions.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;
import static org.springframework.security.test.web.servlet.setup.SecurityMockMvcConfigurers.springSecurity;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.*;

@SpringBootTest
class BackendIntegrationTests {
    @Autowired WebApplicationContext context;
    @Autowired CsvImportService importer;
    @Autowired PlayerRepository players;
    @Autowired ImportReceiptRepository receipts;
    MockMvc mvc;
    @BeforeEach void setup() throws Exception {
        mvc=MockMvcBuilders.webAppContextSetup(context).apply(springSecurity()).build();
        importer.importFile(Path.of("seed/kbo_ppi_2025.csv"),2025);
    }
    @Test void importIsIdempotentAndPreservesRolesAndNulls() throws Exception {
        assertThat(players.count()).isEqualTo(252);
        importer.importFile(Path.of("seed/kbo_ppi_2025.csv"),2025);
        assertThat(players.count()).isEqualTo(252);
        mvc.perform(get("/api/v1/players").param("q","최원준")).andExpect(status().isOk()).andExpect(jsonPath("$.totalElements").value(2));
        mvc.perform(get("/api/v1/rankings").param("type","BATTER")).andExpect(status().isOk())
            .andExpect(jsonPath("$.totalElements").value(129)).andExpect(jsonPath("$.content[0].data.name").value("안현민"))
            .andExpect(jsonPath("$.content[0].rank").value(1))
            .andExpect(jsonPath("$.content[0].data.outsPitched").doesNotExist());
        mvc.perform(get("/api/v1/rankings").param("type","PITCHER")).andExpect(jsonPath("$.totalElements").value(123))
            .andExpect(jsonPath("$.content[0].data.name").value("송승기"));
    }
    @Test void filtersInitialSearchAndComparisonValidation() throws Exception {
        mvc.perform(get("/api/v1/players").param("q","ㅇㅎㅁ")).andExpect(status().isOk()).andExpect(jsonPath("$.totalElements").value(1));
        mvc.perform(get("/api/v1/players").param("minSalary","35000000").param("maxSalary","35000000").param("q","안현민"))
            .andExpect(jsonPath("$.totalElements").value(1));
        mvc.perform(get("/api/v1/players").param("q","%")).andExpect(jsonPath("$.totalElements").value(0));
        mvc.perform(get("/api/v1/rankings").param("page","1").param("size","20")).andExpect(jsonPath("$.content[0].rank").value(21));
        mvc.perform(get("/api/v1/rankings").param("size","101")).andExpect(status().isBadRequest());
        mvc.perform(get("/api/v1/rankings").param("qualified","true")).andExpect(status().isBadRequest());
        mvc.perform(get("/api/v1/comparisons").param("season","2025").param("playerIds","1,2")).andExpect(status().isOk());
        mvc.perform(get("/api/v1/comparisons").param("season","2024").param("playerIds","1,2")).andExpect(status().isBadRequest());
        mvc.perform(get("/api/v1/comparisons").param("season","2025").param("playerIds","1,1")).andExpect(status().isBadRequest());
        mvc.perform(get("/api/v1/players/999999")).andExpect(status().isNotFound());
    }
    @Test void failedCsvDoesNotPublishPartialRows() throws Exception {
        Path broken=Files.createTempFile("kbo-invalid-", ".csv");
        try {
            String original=Files.readString(Path.of("seed/kbo_ppi_2025.csv"));
            Files.writeString(broken,original.replace("165,000,000","INVALID"));
            assertThatThrownBy(()->importer.importFile(broken,2024)).isInstanceOf(IllegalArgumentException.class);
            assertThat(players.existsBySeason(2024)).isFalse();assertThat(receipts.existsById(2024)).isFalse();
            assertThatThrownBy(()->importer.importFile(broken,2025)).isInstanceOf(IllegalArgumentException.class);
            assertThat(players.count()).isEqualTo(252);
        } finally {Files.deleteIfExists(broken);}
    }
    @Test void authenticationProfileAndFavoritesAreProtected() throws Exception {
        mvc.perform(get("/api/v1/me")).andExpect(status().isUnauthorized());
        String signup="{\"username\":\"testfan\",\"password\":\"safe-password-123\",\"nickname\":\"팬\",\"email\":\"fan@example.com\"}";
        mvc.perform(post("/api/v1/auth/signup").contentType("application/json").content(signup)).andExpect(status().isForbidden());
        mvc.perform(post("/api/v1/auth/signup").with(csrf()).contentType("application/json").content(signup))
            .andExpect(status().isCreated()).andExpect(jsonPath("$.passwordHash").doesNotExist());
        mvc.perform(post("/api/v1/auth/login").with(csrf()).contentType("application/json")
            .content("{\"username\":\"testfan\",\"password\":\"incorrect\"}")).andExpect(status().isUnauthorized());
        var login=mvc.perform(post("/api/v1/auth/login").with(csrf()).contentType("application/json")
            .content("{\"username\":\"testfan\",\"password\":\"safe-password-123\"}")).andExpect(status().isOk()).andReturn();
        var session=(MockHttpSession)login.getRequest().getSession(false);
        mvc.perform(get("/api/v1/me").session(session)).andExpect(status().isOk()).andExpect(jsonPath("$.username").value("testfan"));
        mvc.perform(put("/api/v1/me/favorites/1").session(session).with(csrf())).andExpect(status().isNoContent());
        mvc.perform(put("/api/v1/me/favorites/1").session(session).with(csrf())).andExpect(status().isNoContent());
        mvc.perform(get("/api/v1/me/favorites").session(session)).andExpect(jsonPath("$.length()").value(1));
        mvc.perform(get("/api/v1/me/favorites").with(user("other"))).andExpect(status().isNotFound());
        mvc.perform(post("/api/v1/auth/signup").with(csrf()).contentType("application/json")
            .content(signup.replace("testfan","secondfan"))).andExpect(status().isCreated());
        mvc.perform(get("/api/v1/me/favorites").with(user("secondfan"))).andExpect(jsonPath("$.length()").value(0));
        mvc.perform(patch("/api/v1/me").session(session).with(csrf()).contentType("application/json")
            .content("{\"nickname\":\"새이름\",\"email\":\"new@example.com\"}")).andExpect(jsonPath("$.nickname").value("새이름"));
        mvc.perform(post("/api/v1/auth/logout").session(session).with(csrf())).andExpect(status().isNoContent());
    }
    @Test void realCsrfTokenAndSessionFlow() throws Exception {
        var first=mvc.perform(get("/api/v1/auth/csrf")).andExpect(status().isOk()).andReturn();
        var token=com.jayway.jsonpath.JsonPath.<String>read(first.getResponse().getContentAsString(),"$.token");
        var session=(MockHttpSession)first.getRequest().getSession(false);
        String body="{\"username\":\"tokenfan\",\"password\":\"safe-password-123\",\"nickname\":\"팬\",\"email\":\"token@example.com\"}";
        mvc.perform(post("/api/v1/auth/signup").session(session).header("X-CSRF-TOKEN",token).contentType("application/json").content(body)).andExpect(status().isCreated());
        String before=session.getId();
        mvc.perform(post("/api/v1/auth/login").session(session).header("X-CSRF-TOKEN",token).contentType("application/json")
            .content("{\"username\":\"tokenfan\",\"password\":\"safe-password-123\"}")).andExpect(status().isOk());
        assertThat(session.getId()).isNotEqualTo(before);
        mvc.perform(put("/api/v1/me/password").session(session).header("X-CSRF-TOKEN",token).contentType("application/json")
            .content("{\"currentPassword\":\"safe-password-123\",\"newPassword\":\"changed-password-123\"}")).andExpect(status().isNoContent());
        assertThat(session.isInvalid()).isTrue();
        mvc.perform(post("/api/v1/auth/login").with(csrf()).contentType("application/json")
            .content("{\"username\":\"tokenfan\",\"password\":\"safe-password-123\"}")).andExpect(status().isUnauthorized());
        mvc.perform(post("/api/v1/auth/login").with(csrf()).contentType("application/json")
            .content("{\"username\":\"tokenfan\",\"password\":\"changed-password-123\"}")).andExpect(status().isOk());
    }
}
