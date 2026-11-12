package com.daelim.kbo.ingestion;
import java.nio.file.Path;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.*;
import org.springframework.stereotype.Component;
@Component
public class CsvImportRunner implements ApplicationRunner {
    private final CsvImportService importer;
    private final String path;
    private final int season;
    public CsvImportRunner(CsvImportService importer,@Value("${kbo.import.path:}") String path,@Value("${kbo.import.season:2025}") int season) {
        this.importer=importer; this.path=path; this.season=season;
    }
    @Override public void run(ApplicationArguments args) throws Exception {
        if(!path.isBlank()) importer.importFile(Path.of(path),season);
    }
}
