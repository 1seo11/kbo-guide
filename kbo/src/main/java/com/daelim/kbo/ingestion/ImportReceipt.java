package com.daelim.kbo.ingestion;
import jakarta.persistence.*;
import java.time.Instant;
@Entity
public class ImportReceipt {
    @Id private int season;
    private String sha256;
    private int rowCount;
    private Instant importedAt;
    protected ImportReceipt() {}
    public ImportReceipt(int season,String sha256,int rowCount,Instant importedAt) {
        this.season=season; this.sha256=sha256; this.rowCount=rowCount; this.importedAt=importedAt;
    }
    public int getSeason(){return season;}
    public String getSha256(){return sha256;}
    public int getRowCount(){return rowCount;}
    public Instant getImportedAt(){return importedAt;}
}
