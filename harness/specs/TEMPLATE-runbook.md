# Runbook — <system / project>

Audience: operators with less context than the authors. Every step was executed at least once by
the harness and its output recorded; steps that were not executed are marked **(untested)**.

## 0. Overview

- What the system does, in two sentences. Owners / escalation contact.
- Architecture diagram or link. Environments and their endpoints.

## 1. Prerequisites

Tools (with versions), access (roles, VPN, profiles — names only), repositories and branches.

## 2. Procedures

Each procedure: purpose → preconditions → steps (numbered, one command per step, expected output
shown) → verification → rollback.

### 2.1 Deploy

### 2.1a Promote / abort (progressive releases: canary, blue/green, rings — from `deployment.md`)

### 2.2 Rollback (method and target time from `deployment.md` §8; roll forward when data cannot go back)

### 2.3 Scale / resize

### 2.4 Backup and restore

### 2.5 Rotate credentials

### 2.6 Routine maintenance (patching, certificate renewal, cleanup)

## 3. Monitoring and alerts

| Signal | Where (dashboard / query) | Threshold | Action |
|---|---|---|---|

## 4. Troubleshooting

| Symptom | Likely cause | How to confirm | Fix |
|---|---|---|---|

## 5. Known limitations and deferred work

## 6. Change log of this runbook
