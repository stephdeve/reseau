package com.network.manager.model.entity;

public enum UserRole {
    ROLE_ADMIN,
    ROLE_NETWORK_ADMIN,
    ROLE_USER,
    ROLE_GUEST;

    public boolean isAdmin() {
        return this == ROLE_ADMIN || this == ROLE_NETWORK_ADMIN;
    }
}
