package com.daelim.kbo.member;
import com.daelim.kbo.common.PageResponse;
import org.springframework.web.bind.annotation.*;
@RestController @RequestMapping("/api/v1/admin") @Role("ADMIN")
public class AdminController {
    private final MemberService members;
    public AdminController(MemberService members){this.members=members;}
    @GetMapping("/members") public PageResponse<MemberView> list(@RequestParam(defaultValue="0") int page,@RequestParam(defaultValue="20") int size){return members.list(page,size);}
}
