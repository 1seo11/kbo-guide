package com.daelim.kbo.ingestion;
import java.util.*;
import org.springframework.web.bind.annotation.*;
@RestController
@RequestMapping("/api/v1")
public class DataStatusController {
    private final ImportReceiptRepository receipts;
    public DataStatusController(ImportReceiptRepository receipts){this.receipts=receipts;}
    public record DataStatus(int season,int rowCount,java.time.Instant importedAt,String sha256) {}
    @GetMapping("/data-status") public List<DataStatus> status(){return receipts.findAll().stream().map(r->new DataStatus(r.getSeason(),r.getRowCount(),r.getImportedAt(),r.getSha256())).toList();}
    @GetMapping("/seasons") public List<Integer> seasons(){return receipts.findAll().stream().map(ImportReceipt::getSeason).sorted(Comparator.reverseOrder()).toList();}
    @GetMapping("/metrics") public Map<String,Object> metrics(){return Map.ofEntries(
        Map.entry("groupProductivity","비교 집단의 평균 성과를 나타내는 기준값입니다. CSV의 평균_생산성을 표시하며, 연차그룹이 함께 제공됩니다. 집단에 포함된 선수 조건과 타자·투수별 집계 방식은 분석 담당자의 확인이 필요합니다."),
        Map.entry("groupSalary","비교 집단 선수들의 평균 연봉을 나타내는 기준값입니다. CSV의 평균_연봉을 표시합니다. 집단 구성, 가중 평균 여부, 금액 단위는 분석 담당자의 확인이 필요합니다."),
        Map.entry("battingDetail","타자의 세부 경기 기록을 점수로 평가한 분석 항목입니다. CSV의 타자_세부점수를 표시합니다. 안타·장타·볼넷 등 어떤 기록을 얼마나 반영했는지는 원본 산정 기준 확인 전에는 확정할 수 없습니다."),
        Map.entry("productivity","타자의 공격 성과를 종합해서 나타내는 분석 점수입니다. CSV의 생산성_총점을 표시하며 타율이나 OPS 자체와는 다릅니다. 세부점수·헛스윙 감점 등의 실제 반영 방식과 가중치는 아직 확인되지 않았습니다."),
        Map.entry("valuePercent","CSV의 가성비(%) 원본 분석 값. 연봉 대비 성과를 비교하기 위한 지표이며 정확한 산식은 미확인입니다."),
        Map.entry("finalScore","선수의 성과를 최종 평가한 분석 점수입니다. CSV의 최종점수를 표시하며 연봉 대비 효율을 나타내는 가성비(%)와 별도입니다. 타자·투수별 반영 항목과 보정·반올림 규칙은 원본 분석 코드 확인이 필요합니다."),
        Map.entry("ops","CSV의 자체_OPS. 공식 OPS와 동일한지 미확인입니다."),
        Map.entry("ra9","CSV의 자체_RA9. 평균자책점(ERA)과 다른 항목이므로 ERA로 대체하지 않습니다."),
        Map.entry("salaryUnit","KRW"),Map.entry("pitchingUnit","outs"),Map.entry("metricVersion","provided-csv-unverified"),
        Map.entry("rankingPolicy","필터 결과를 정렬합니다. 통합 가성비 비교 가능성은 미확인이므로 역할별 조회를 권장합니다."));}
}
