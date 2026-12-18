package com.mm.fund.common.constant;

/**
 * Transaction type enum
 */
public enum TransactionType {
    BUY(0, "Buy"),
    SELL(1, "Sell");

    private final int code;
    private final String description;

    TransactionType(int code, String description) {
        this.code = code;
        this.description = description;
    }

    public int getCode() {
        return code;
    }

    public String getDescription() {
        return description;
    }

    public static TransactionType fromCode(int code) {
        for (TransactionType type : values()) {
            if (type.getCode() == code) {
                return type;
            }
        }
        throw new IllegalArgumentException("Invalid transaction type code: " + code);
    }
}