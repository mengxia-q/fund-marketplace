package com.mm.fund.mcp.config;

import com.mm.fund.mcp.tools.FundTools;
import org.springframework.ai.tool.ToolCallback;
import org.springframework.ai.tool.ToolCallbacks;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

import java.util.List;

@Configuration
public class McpConfig {

    @Bean
    public List<ToolCallback> toolCallbacks(FundTools fundTools) {
        return List.of(
                ToolCallbacks.from(fundTools));
    }
}
