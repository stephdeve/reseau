package com.network.manager.exception;

public class MikrotikOperationException extends RuntimeException {
    
    public MikrotikOperationException(String message) {
        super(message);
    }
    
    public MikrotikOperationException(String message, Throwable cause) {
        super(message, cause);
    }
}
