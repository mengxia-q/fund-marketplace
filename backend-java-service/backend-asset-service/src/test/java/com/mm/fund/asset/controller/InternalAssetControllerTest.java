package com.mm.fund.asset.controller;

import com.mm.fund.asset.service.UserAssetService;
import org.junit.jupiter.api.Test;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class InternalAssetControllerTest {

    private final UserAssetService userAssetService = mock(UserAssetService.class);

    @Test
    void correctTokenIsAccepted() {
        when(userAssetService.getUserAssetsWithPnl(7L)).thenReturn(List.of());
        var controller = new InternalAssetController(userAssetService, "s3cret");

        assertEquals(List.of(), controller.getUserHoldings(7L, "s3cret"));
    }

    @Test
    void wrongOrMissingTokenIsRejected() {
        var controller = new InternalAssetController(userAssetService, "s3cret");

        assertThrows(ResponseStatusException.class, () -> controller.getUserHoldings(7L, "wrong"));
        assertThrows(ResponseStatusException.class, () -> controller.getUserHoldings(7L, null));
        verifyNoInteractions(userAssetService);
    }

    @Test
    void unconfiguredTokenFailsClosed() {
        var controller = new InternalAssetController(userAssetService, "");

        assertThrows(ResponseStatusException.class, () -> controller.getUserHoldings(7L, ""));
        verifyNoInteractions(userAssetService);
    }
}
