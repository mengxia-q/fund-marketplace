package com.mm.fund.product.market;

import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;

/** Public, read-only market context: the latest daily close of each supported index. */
@RestController
public class MarketIndexController {

    private final MarketIndexService service;

    public MarketIndexController(MarketIndexService service) {
        this.service = service;
    }

    @GetMapping("/public/market/indices")
    public List<IndexSummary> list() {
        return service.summaries();
    }

    @GetMapping("/public/market/indices/{code}")
    public ResponseEntity<IndexSummary> get(@PathVariable("code") String code) {
        return service.summary(code)
                .map(ResponseEntity::ok)
                .orElseGet(() -> ResponseEntity.status(HttpStatus.NOT_FOUND).body(IndexSummary.unavailable(
                        code, null, "The platform has no data for '" + code + "'. Available indices: "
                                + MarketIndex.supportedList() + ".")));
    }
}
