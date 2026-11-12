package com.daelim.kbo.dataset;

import com.daelim.kbo.common.NotFoundException;
import com.daelim.kbo.player.KoreanSearch;
import org.apache.commons.csv.CSVFormat;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;

@Service
public class DatasetService {
    private final Path root;
    private final Map<String,Map<String,String>> players=new LinkedHashMap<>();
    private final Map<String,List<Map<String,String>>> scores=new HashMap<>(), metrics=new HashMap<>(), teams=new HashMap<>();
    private final Map<String,List<Map<String,String>>> values=new HashMap<>(), features=new HashMap<>();
    private final List<Integer> seasons;
    public DatasetService(@Value("${kbo.dataset.path:../data}") String directory) throws IOException {
        root=Path.of(directory).toAbsolutePath().normalize();
        for(var r:read("02_players/player_seasons.csv")) {
            String key=key(r);
            if(players.putIfAbsent(key,r)!=null) throw new IOException("Duplicate player-season in CSV");
        }
        load("04_scores/context_v4/performance_scores_v4.csv",scores);
        load("04_scores/context_v4/value_candidates_v4.csv",values);
        load("04_scores/context_v4/feature_contributions.csv",features);
        load("03_curated_games/official_metrics.csv",metrics);load("02_players/player_season_teams.csv",teams);
        seasons=players.values().stream().map(r->Integer.valueOf(r.get("season"))).distinct().sorted(Comparator.reverseOrder()).toList();
    }
    private static String key(Map<String,String> r){return r.get("player_id")+":"+r.get("season");}
    private List<Map<String,String>> read(String file) throws IOException {
        try(var reader=new PushbackReader(Files.newBufferedReader(root.resolve(file),StandardCharsets.UTF_8),1)) {
            int c=reader.read();if(c!=-1&&c!='\uFEFF')reader.unread(c);
            try(var csv=CSVFormat.DEFAULT.builder().setHeader().setSkipHeaderRecord(true).get().parse(reader)) {
                var result=new ArrayList<Map<String,String>>();
                for(var r:csv) result.add(Collections.unmodifiableMap(new LinkedHashMap<>(r.toMap())));
                return List.copyOf(result);
            }
        }
    }
    private void load(String file,Map<String,List<Map<String,String>>> target) throws IOException {
        for(var r:read(file)) {
            if(!players.containsKey(key(r)))throw new IOException("Unmatched player-season in "+file);
            target.computeIfAbsent(key(r),k->new ArrayList<>()).add(r);
        }
    }
    public Map<String,Object> status(){return Map.of("seasons",seasons,"playerSeasons",players.size(),"players",players.values().stream().map(r->r.get("player_id")).distinct().count(),"modelStatus","experimental_v4","roiStatus","experimental_candidates","reloadPolicy","restart_after_CSV_update","summary",seasons.stream().map(year->Map.of("season",year,"scored",scores.values().stream().flatMap(List::stream).filter(r->r.get("season").equals(""+year)&&!r.get("performance_score").isBlank()).count(),"valueScored",values.values().stream().flatMap(List::stream).filter(r->r.get("season").equals(""+year)&&!r.get("standardized_gap").isBlank()).count())).toList());}
    /** Immutable source rows for the manager game's versioned player snapshots. */
    public List<Map<String,String>> managerRows() {
        var result=new ArrayList<Map<String,String>>();
        players.forEach((key,p)->scores.getOrDefault(key,List.of()).forEach(s->{
            var row=new LinkedHashMap<>(p);
            row.put("role",s.getOrDefault("role",""));
            row.put("performance_score",s.getOrDefault("performance_score",""));
            result.add(Collections.unmodifiableMap(row));
        }));
        return List.copyOf(result);
    }
    private Map<String,Object> view(String key,String role){
        var p=players.get(key);var result=new LinkedHashMap<String,Object>();
        result.put("player",p);
        result.put("scores",scores.getOrDefault(key,List.of()).stream().filter(s->role==null||role.equals(s.get("role"))).toList());
        result.put("values",values.getOrDefault(key,List.of()).stream().filter(s->role==null||role.equals(s.get("role"))).toList());
        result.put("photoUrl",p.getOrDefault("display_photo_local_path","").isBlank()?null:"/api/v1/dataset/photos/"+p.get("player_id")+"/"+p.get("season"));
        return result;
    }
    private Double score(String key,String role){return scores.getOrDefault(key,List.of()).stream().filter(r->role.equals(r.get("role"))).map(r->r.get("performance_score")).filter(s->s!=null&&!s.isBlank()).map(Double::valueOf).findFirst().orElse(null);}
    private Double value(String key,String role){return values.getOrDefault(key,List.of()).stream().filter(r->role.equals(r.get("role"))).map(r->r.get("standardized_gap")).filter(s->s!=null&&!s.isBlank()).map(Double::valueOf).findFirst().orElse(null);}
    public Map<String,Object> search(int season,String role,String q,String team,int page,int size,boolean scoredOnly,String position,String sort) {
        if(!seasons.contains(season)||!Set.of("batter","starter","reliever").contains(role)||page<0||size<1||size>100)throw new IllegalArgumentException("시즌·역할·페이지 범위를 확인하세요.");
        if(!Set.of("performance","value").contains(sort))throw new IllegalArgumentException("정렬 기준을 확인하세요.");
        String query=q==null?"":q.strip().toLowerCase(Locale.ROOT);
        var keys=players.entrySet().stream().filter(e->e.getValue().get("season").equals(""+season))
            .filter(e->scores.getOrDefault(e.getKey(),List.of()).stream().anyMatch(s->role.equals(s.get("role"))))
            .filter(e->query.isBlank()||e.getValue().get("season_name").toLowerCase(Locale.ROOT).contains(query)||e.getValue().get("current_name").toLowerCase(Locale.ROOT).contains(query)||KoreanSearch.initials(e.getValue().get("season_name")).contains(query))
            .filter(e->team==null||team.isBlank()||teams.getOrDefault(e.getKey(),List.of()).stream().anyMatch(t->team.equals(t.get("team"))))
            .filter(e->position==null||position.isBlank()||position.equals(e.getValue().get("primary_position")))
            .map(Map.Entry::getKey).filter(k->!scoredOnly||score(k,role)!=null)
            .sorted(Comparator.comparing((String k)->sort.equals("value")?value(k,role):score(k,role),Comparator.nullsLast(Comparator.reverseOrder())).thenComparing(k->players.get(k).get("season_name")).thenComparing(k->k)).toList();
        long from=(long)page*size;
        var content=from>=keys.size()?List.of():keys.subList((int)from,(int)Math.min(from+size,keys.size())).stream().map(k->view(k,role)).toList();
        return Map.of("content",content,"totalElements",keys.size(),"page",page,"size",size,"totalPages",(keys.size()+size-1)/size);
    }
    public Map<String,Object> detail(UUID id,int season) {
        String key=id+":"+season;if(!players.containsKey(key))throw new NotFoundException("해당 시즌 선수 정보가 없습니다.");
        var result=view(key,null);result.put("metrics",metrics.getOrDefault(key,List.of()));result.put("teams",teams.getOrDefault(key,List.of()));result.put("features",features.getOrDefault(key,List.of()));return result;
    }
    public Path photo(UUID id,int season) throws IOException {
        var p=players.get(id+":"+season);if(p==null)throw new NotFoundException("사진이 없습니다.");
        String relative=p.getOrDefault("display_photo_local_path","");if(relative.isBlank())throw new NotFoundException("사진이 없습니다.");
        Path allowed=root.resolve("02_players/photos").toRealPath();Path image=root.resolve(relative).normalize();
        if(!Files.isRegularFile(image)||!image.toRealPath().startsWith(allowed)||!image.getFileName().toString().startsWith(id+"."))throw new NotFoundException("사진이 없습니다.");
        return image;
    }
}
