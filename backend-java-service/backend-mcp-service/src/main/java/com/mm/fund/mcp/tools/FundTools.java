package com.mm.fund.mcp.tools;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.mm.fund.mcp.client.AssetClient;
import com.mm.fund.mcp.client.ProductClient;
import feign.FeignException;
import org.springframework.ai.tool.annotation.Tool;
import org.springframework.stereotype.Component;

@Component
public class FundTools {

    private final AssetClient assetClient;
    private final ProductClient productClient;
    private final ObjectMapper objectMapper;

    public FundTools(AssetClient assetClient, ProductClient productClient, ObjectMapper objectMapper) {
        this.assetClient = assetClient;
        this.productClient = productClient;
        this.objectMapper = objectMapper;
    }

    @Tool(description = "Get the current user's asset holdings and balance. The user id is supplied by the platform, not by the model.")
    public String getUserAssets(
            @com.fasterxml.jackson.annotation.JsonProperty(value = "userId", required = true) String userId) {
        try {
            Long userIdLong = Long.parseLong(userId);
            Object result = assetClient.getUserAssets(userIdLong);
            return objectMapper.writeValueAsString(result);
        } catch (Exception e) {
            return "Error fetching user assets: " + e.getMessage();
        }
    }

    @Tool(description = "Get list of all available funds in the marketplace")
    public String getFundList() {
        try {
            Object result = productClient.getFundList();
            return objectMapper.writeValueAsString(result);
        } catch (Exception e) {
            return "Error fetching fund list: " + e.getMessage();
        }
    }

    @Tool(description = "Get detailed information about a specific fund by fund code")
    public String getFundDetail(
            @com.fasterxml.jackson.annotation.JsonProperty(value = "fundCode", required = true) String fundCode) {
        try {
            Object result = productClient.getFundDetail(fundCode);
            return objectMapper.writeValueAsString(result);
        } catch (Exception e) {
            return "Error fetching fund detail: " + e.getMessage();
        }
    }

    @Tool(description = "Latest daily close of a US stock market index and its change over the previous day, "
            + "one month and year to date, from FRED (Federal Reserve Bank of St. Louis). Supported: SP500 "
            + "(S&P 500) and NASDAQ100 (Nasdaq-100); any other index has no data. Daily closes, not real-time "
            + "quotes. Market context only: the platform's funds are simulated and do not track these indices.")
    public String getIndexLevel(
            @com.fasterxml.jackson.annotation.JsonProperty(value = "indexCode", required = true) String indexCode) {
        try {
            Object result = productClient.getIndexSummary(indexCode);
            return objectMapper.writeValueAsString(result);
        } catch (FeignException.NotFound e) {
            // The product service explains which indices exist; pass that on so the answer can say so.
            return e.contentUTF8();
        } catch (Exception e) {
            return "Error fetching index data: " + e.getMessage();
        }
    }
}
