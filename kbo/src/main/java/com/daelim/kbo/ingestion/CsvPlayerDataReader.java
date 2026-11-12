package com.daelim.kbo.ingestion;

import com.daelim.kbo.player.*;
import java.io.*;
import java.math.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import org.apache.commons.csv.*;
import org.springframework.stereotype.Component;

@Component
public class CsvPlayerDataReader implements PlayerDataReader {
    @Override public List<PlayerData> read(Path path, int season) throws IOException {
        if (season < 1982 || season > 2100) throw new IllegalArgumentException("시즌 범위를 확인하세요.");
        try (var reader = new PushbackReader(Files.newBufferedReader(path, StandardCharsets.UTF_8), 1)) {
            int first=reader.read(); if (first != -1 && first != '\uFEFF') reader.unread(first);
            try (var parser = CSVFormat.DEFAULT.builder().setHeader().setSkipHeaderRecord(true).get().parse(reader)) {
                List<String> headers=List.of("선수","포지션","연봉","연차","연봉(억)","연차그룹","가성비(%)","최종점수",
                    "타석수","자체_OPS","타자_세부점수","헛스윙_감점","생산성_총점","투구이닝","자체_RA9",
                    "투수_세부점수","초구_가산점","억제력_총점","평균_생산성","평균_연봉");
                if (!parser.getHeaderMap().keySet().containsAll(headers)) throw new IllegalArgumentException("CSV 필수 컬럼이 없습니다.");
                var result=new ArrayList<PlayerData>(); var keys=new HashSet<String>();
                for (CSVRecord r : parser) {
                    try {
                        String name=required(r,"선수");
                        PlayerType type=switch(required(r,"포지션")) {
                            case "타자" -> PlayerType.BATTER; case "투수" -> PlayerType.PITCHER;
                            default -> throw new IllegalArgumentException("타자/투수 구분을 확인하세요.");
                        };
                        if (!keys.add(type+":"+name)) throw new IllegalArgumentException("같은 역할에 중복 이름이 있습니다. 출처 ID가 필요합니다.");
                        long salary=new BigDecimal(required(r,"연봉").replace(",", "")).longValueExact();
                        if (salary<=0) throw new IllegalArgumentException("연봉은 양수여야 합니다.");
                        if (number(r,"연봉(억)").multiply(new BigDecimal("100000000")).compareTo(BigDecimal.valueOf(salary))!=0)
                            throw new IllegalArgumentException("연봉 단위가 일치하지 않습니다.");
                        int years=number(r,"연차").intValueExact(); if(years<0) throw new IllegalArgumentException("연차가 음수입니다.");
                        boolean batter=type==PlayerType.BATTER;
                        Integer pa=batter ? number(r,"타석수").intValueExact():null;
                        Integer outs=batter?null:number(r,"투구이닝").multiply(BigDecimal.valueOf(3)).setScale(0,RoundingMode.HALF_UP).intValueExact();
                        if ((pa!=null&&pa<0)||(outs!=null&&outs<0)) throw new IllegalArgumentException("출장 기록이 음수입니다.");
                        result.add(new PlayerData(season,name,type,salary,years,required(r,"연차그룹"),number(r,"가성비(%)"),number(r,"최종점수"),
                            pa,batter?number(r,"자체_OPS"):null,batter?number(r,"타자_세부점수"):null,batter?number(r,"헛스윙_감점"):null,
                            batter?number(r,"생산성_총점"):null,outs,batter?null:number(r,"자체_RA9"),batter?null:number(r,"투수_세부점수"),
                            batter?null:number(r,"초구_가산점"),batter?null:number(r,"억제력_총점"),number(r,"평균_생산성"),number(r,"평균_연봉")));
                    } catch (IllegalArgumentException|ArithmeticException ex) {
                        throw new IllegalArgumentException("CSV 데이터 행 "+r.getRecordNumber()+": "+ex.getMessage(),ex);
                    }
                }
                if(result.isEmpty()) throw new IllegalArgumentException("CSV 데이터가 비어 있습니다.");
                return List.copyOf(result);
            }
        }
    }
    private static String required(CSVRecord r,String key) {
        String value=r.get(key).trim(); if(value.isEmpty()) throw new IllegalArgumentException(key+" 값이 없습니다."); return value;
    }
    private static BigDecimal number(CSVRecord r,String key) { return new BigDecimal(required(r,key)); }
}
