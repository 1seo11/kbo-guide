package com.daelim.kbo.dataset;
import org.springframework.web.bind.annotation.*;
import org.springframework.http.*;
import org.springframework.core.io.FileSystemResource;
import java.util.*;
import java.io.IOException;
import java.nio.file.Files;

@RestController
@RequestMapping("/api/v1/dataset")
public class DatasetController {
    private final DatasetService service;
    public DatasetController(DatasetService service){this.service=service;}
    @GetMapping("/status") public Map<String,Object> status(){return service.status();}
    @GetMapping("/players") public Map<String,Object> search(@RequestParam(defaultValue="2026") int season,@RequestParam(defaultValue="batter") String role,@RequestParam(required=false) String q,@RequestParam(required=false) String team,@RequestParam(defaultValue="0") int page,@RequestParam(defaultValue="24") int size,@RequestParam(defaultValue="false") boolean scoredOnly,@RequestParam(required=false) String position,@RequestParam(defaultValue="performance") String sort){return service.search(season,role,q,team,page,size,scoredOnly,position,sort);}
    @GetMapping("/players/{id}/{season}") public Map<String,Object> detail(@PathVariable UUID id,@PathVariable int season){return service.detail(id,season);}
    @GetMapping("/photos/{id}/{season}") public ResponseEntity<FileSystemResource> photo(@PathVariable UUID id,@PathVariable int season) throws IOException {
        var path=service.photo(id,season);String type=Files.probeContentType(path);
        return ResponseEntity.ok().contentType(MediaType.parseMediaType(type==null?"application/octet-stream":type)).cacheControl(CacheControl.noCache()).body(new FileSystemResource(path));
    }
}
