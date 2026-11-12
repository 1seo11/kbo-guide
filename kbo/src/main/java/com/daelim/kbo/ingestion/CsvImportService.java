package com.daelim.kbo.ingestion;
import com.daelim.kbo.player.*;
import java.io.IOException;
import java.nio.file.*;
import java.security.*;
import java.time.Instant;
import java.util.HexFormat;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class CsvImportService {
    private final PlayerDataReader reader;
    private final PlayerRepository players;
    private final ImportReceiptRepository receipts;
    public CsvImportService(PlayerDataReader reader,PlayerRepository players,ImportReceiptRepository receipts) {
        this.reader=reader; this.players=players; this.receipts=receipts;
    }
    @Transactional(rollbackFor=Exception.class)
    public ImportReceipt importFile(Path path,int season) throws IOException {
        String hash;
        try { hash=HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(path))); }
        catch(NoSuchAlgorithmException ex) {throw new IllegalStateException(ex);}
        var existing=receipts.findById(season);
        if(existing.isPresent()) {
            if(existing.get().getSha256().equals(hash)) return existing.get();
            throw new IllegalArgumentException("이미 적재된 시즌의 파일이 변경됐습니다. 기존 선수 ID를 보존하는 갱신 정책이 필요합니다.");
        }
        if(players.existsBySeason(season)) throw new IllegalArgumentException("기존 시즌 데이터가 있습니다.");
        var rows=reader.read(path,season); var now=Instant.now();
        players.saveAll(rows.stream().map(d->new PlayerRecord(d,now)).toList());
        return receipts.save(new ImportReceipt(season,hash,rows.size(),now));
    }
}
