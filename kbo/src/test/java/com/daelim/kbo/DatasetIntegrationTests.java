package com.daelim.kbo;
import org.junit.jupiter.api.*;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.web.servlet.*;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.web.context.WebApplicationContext;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;
import static org.springframework.security.test.web.servlet.setup.SecurityMockMvcConfigurers.springSecurity;

@SpringBootTest
class DatasetIntegrationTests {
    @Autowired WebApplicationContext context;
    MockMvc mvc;
    @BeforeEach void setup(){mvc=MockMvcBuilders.webAppContextSetup(context).apply(springSecurity()).build();}
    @Test void currentDatasetIsPublicAndSeparateFromLegacy() throws Exception {
        mvc.perform(get("/api/v1/dataset/status")).andExpect(status().isOk()).andExpect(jsonPath("$.playerSeasons").value(1765)).andExpect(jsonPath("$.modelStatus").value("experimental_v4")).andExpect(jsonPath("$.summary[0].scored").value(245)).andExpect(jsonPath("$.summary[0].valueScored").value(207));
        mvc.perform(get("/data-players.html")).andExpect(status().isOk());
    }
    @Test void seasonRoleAndSampleFiltersWork() throws Exception {
        mvc.perform(get("/api/v1/dataset/players").param("season","2026").param("role","reliever").param("scoredOnly","true"))
            .andExpect(status().isOk()).andExpect(jsonPath("$.totalElements").value(88)).andExpect(jsonPath("$.content[0].scores[0].role").value("reliever"))
            .andExpect(jsonPath("$.content[0].values[0].role").value("reliever"));
        mvc.perform(get("/api/v1/dataset/players").param("season","2026").param("role","batter").param("scoredOnly","true"))
            .andExpect(status().isOk()).andExpect(jsonPath("$.totalElements").value(95));
        mvc.perform(get("/api/v1/dataset/players").param("q","ㅊㅈㅎ").param("team","NC")).andExpect(status().isOk()).andExpect(jsonPath("$.totalElements").value(1));
    }
    @Test void missingSalaryAndHistoricalPhotoStayExplicit() throws Exception {
        mvc.perform(get("/api/v1/dataset/players/003863cb-204c-59cf-b690-86db6779ec07/2024"))
            .andExpect(status().isOk()).andExpect(jsonPath("$.player.salary_amount").value(""))
            .andExpect(jsonPath("$.player.photo_match_type").value("current_profile_fallback"))
            .andExpect(jsonPath("$.scores[0].ROI").value(""));
        mvc.perform(get("/api/v1/dataset/photos/003863cb-204c-59cf-b690-86db6779ec07/2024"))
            .andExpect(status().isOk()).andExpect(content().contentTypeCompatibleWith("image/jpeg"));
    }
    @Test void invalidRequestsAndUnknownPhotosAreRejected() throws Exception {
        mvc.perform(get("/api/v1/dataset/players").param("sort","unknown")).andExpect(status().isBadRequest());
        mvc.perform(get("/api/v1/dataset/players").param("size","101")).andExpect(status().isBadRequest());
        mvc.perform(get("/api/v1/dataset/players").param("role","all")).andExpect(status().isBadRequest());
        mvc.perform(get("/api/v1/dataset/photos/not-a-uuid/2026")).andExpect(status().isBadRequest());
        mvc.perform(get("/api/v1/dataset/photos/00000000-0000-0000-0000-000000000000/2026")).andExpect(status().isNotFound());
    }
    @Test void positionValueRankingUsesBroaderCohorts() throws Exception {
        mvc.perform(get("/api/v1/dataset/players").param("season","2026").param("role","batter").param("position","3루수").param("sort","value").param("scoredOnly","true"))
            .andExpect(status().isOk()).andExpect(jsonPath("$.content[0].player.season_name").value("김도영"))
            .andExpect(jsonPath("$.content[0].values[0].position_value_rank").value("1"))
            .andExpect(jsonPath("$.content[0].values[0].group_n").value("16"));
    }
}
