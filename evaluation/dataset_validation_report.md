# Dataset Validation Report

- Generated: 2026-12-14T11:22:56+00:00 by `scripts/qa/validate_datasets.py` (regenerated, not hand-written)
- URL live check: OFF (use --check-urls)
- Total findings: **53** — HIGH: 1, MEDIUM: 33, LOW: 19 — worst: **HIGH**

| Severity | Dataset | Code | Message |
|---|---|---|---|
| HIGH | student_profiles | `CONTRACT_COVERAGE` | No profile contains an explicit gap statement (e.g. 'no experience with Docker or Kubernetes') required by ARCHITECTURE.md section 4 — CONFIRMED_GAP classification cannot be exercised against supplied data |
| MEDIUM | learning_resources | `ENUM_DRIFT` | res-010: resource_type 'Guide' not in contract enum ['Book', 'Course', 'Documentation', 'Lab', 'Tutorial'] (ARCHITECTURE.md section 4) |
| MEDIUM | learning_resources | `ENUM_DRIFT` | res-018: resource_type 'Guide' not in contract enum ['Book', 'Course', 'Documentation', 'Lab', 'Tutorial'] (ARCHITECTURE.md section 4) |
| MEDIUM | learning_resources | `ENUM_DRIFT` | res-020: resource_type 'Guide' not in contract enum ['Book', 'Course', 'Documentation', 'Lab', 'Tutorial'] (ARCHITECTURE.md section 4) |
| MEDIUM | learning_resources | `ENUM_DRIFT` | res-029: resource_type 'Interactive' not in contract enum ['Book', 'Course', 'Documentation', 'Lab', 'Tutorial'] (ARCHITECTURE.md section 4) |
| MEDIUM | learning_resources | `ENUM_DRIFT` | res-030: resource_type 'Interactive' not in contract enum ['Book', 'Course', 'Documentation', 'Lab', 'Tutorial'] (ARCHITECTURE.md section 4) |
| MEDIUM | learning_resources | `ENUM_DRIFT` | res-033: resource_type 'Guide' not in contract enum ['Book', 'Course', 'Documentation', 'Lab', 'Tutorial'] (ARCHITECTURE.md section 4) |
| MEDIUM | learning_resources | `ENUM_DRIFT` | res-034: resource_type 'Guide' not in contract enum ['Book', 'Course', 'Documentation', 'Lab', 'Tutorial'] (ARCHITECTURE.md section 4) |
| MEDIUM | learning_resources | `ENUM_DRIFT` | res-041: resource_type 'Guide' not in contract enum ['Book', 'Course', 'Documentation', 'Lab', 'Tutorial'] (ARCHITECTURE.md section 4) |
| MEDIUM | learning_resources | `ENUM_DRIFT` | res-050: resource_type 'Guide' not in contract enum ['Book', 'Course', 'Documentation', 'Lab', 'Tutorial'] (ARCHITECTURE.md section 4) |
| MEDIUM | learning_resources | `ENUM_DRIFT` | res-061: resource_type 'Guide' not in contract enum ['Book', 'Course', 'Documentation', 'Lab', 'Tutorial'] (ARCHITECTURE.md section 4) |
| MEDIUM | learning_resources | `ENUM_DRIFT` | res-068: resource_type 'Interactive' not in contract enum ['Book', 'Course', 'Documentation', 'Lab', 'Tutorial'] (ARCHITECTURE.md section 4) |
| MEDIUM | learning_resources | `ENUM_DRIFT` | res-076: resource_type 'Interactive' not in contract enum ['Book', 'Course', 'Documentation', 'Lab', 'Tutorial'] (ARCHITECTURE.md section 4) |
| MEDIUM | learning_resources | `ENUM_DRIFT` | res-077: resource_type 'Interactive' not in contract enum ['Book', 'Course', 'Documentation', 'Lab', 'Tutorial'] (ARCHITECTURE.md section 4) |
| MEDIUM | learning_resources | `ENUM_DRIFT` | res-079: resource_type 'Interactive' not in contract enum ['Book', 'Course', 'Documentation', 'Lab', 'Tutorial'] (ARCHITECTURE.md section 4) |
| MEDIUM | learning_resources | `ENUM_DRIFT` | res-080: resource_type 'Interactive' not in contract enum ['Book', 'Course', 'Documentation', 'Lab', 'Tutorial'] (ARCHITECTURE.md section 4) |
| MEDIUM | learning_resources | `ENUM_DRIFT` | res-081: resource_type 'Guide' not in contract enum ['Book', 'Course', 'Documentation', 'Lab', 'Tutorial'] (ARCHITECTURE.md section 4) |
| MEDIUM | learning_resources | `ENUM_DRIFT` | res-083: resource_type 'Guide' not in contract enum ['Book', 'Course', 'Documentation', 'Lab', 'Tutorial'] (ARCHITECTURE.md section 4) |
| MEDIUM | learning_resources | `ENUM_DRIFT` | res-086: resource_type 'Guide' not in contract enum ['Book', 'Course', 'Documentation', 'Lab', 'Tutorial'] (ARCHITECTURE.md section 4) |
| MEDIUM | learning_resources | `ENUM_DRIFT` | res-087: resource_type 'Guide' not in contract enum ['Book', 'Course', 'Documentation', 'Lab', 'Tutorial'] (ARCHITECTURE.md section 4) |
| MEDIUM | learning_resources | `ENUM_DRIFT` | res-092: resource_type 'Guide' not in contract enum ['Book', 'Course', 'Documentation', 'Lab', 'Tutorial'] (ARCHITECTURE.md section 4) |
| MEDIUM | learning_resources | `ENUM_DRIFT` | res-093: resource_type 'Guide' not in contract enum ['Book', 'Course', 'Documentation', 'Lab', 'Tutorial'] (ARCHITECTURE.md section 4) |
| MEDIUM | learning_resources | `ENUM_DRIFT` | res-096: resource_type 'Guide' not in contract enum ['Book', 'Course', 'Documentation', 'Lab', 'Tutorial'] (ARCHITECTURE.md section 4) |
| MEDIUM | learning_resources | `ENUM_DRIFT` | res-105: resource_type 'Interactive' not in contract enum ['Book', 'Course', 'Documentation', 'Lab', 'Tutorial'] (ARCHITECTURE.md section 4) |
| MEDIUM | learning_resources | `ENUM_DRIFT` | res-111: resource_type 'Interactive' not in contract enum ['Book', 'Course', 'Documentation', 'Lab', 'Tutorial'] (ARCHITECTURE.md section 4) |
| MEDIUM | learning_resources | `ENUM_DRIFT` | res-114: resource_type 'Guide' not in contract enum ['Book', 'Course', 'Documentation', 'Lab', 'Tutorial'] (ARCHITECTURE.md section 4) |
| MEDIUM | learning_resources | `ENUM_DRIFT` | res-121: resource_type 'Interactive' not in contract enum ['Book', 'Course', 'Documentation', 'Lab', 'Tutorial'] (ARCHITECTURE.md section 4) |
| MEDIUM | learning_resources | `ENUM_DRIFT` | res-124: resource_type 'Guide' not in contract enum ['Book', 'Course', 'Documentation', 'Lab', 'Tutorial'] (ARCHITECTURE.md section 4) |
| MEDIUM | learning_resources | `ENUM_DRIFT` | res-126: resource_type 'Guide' not in contract enum ['Book', 'Course', 'Documentation', 'Lab', 'Tutorial'] (ARCHITECTURE.md section 4) |
| MEDIUM | learning_resources | `ENUM_DRIFT` | res-130: resource_type 'Guide' not in contract enum ['Book', 'Course', 'Documentation', 'Lab', 'Tutorial'] (ARCHITECTURE.md section 4) |
| MEDIUM | learning_resources | `ENUM_DRIFT` | res-134: resource_type 'Guide' not in contract enum ['Book', 'Course', 'Documentation', 'Lab', 'Tutorial'] (ARCHITECTURE.md section 4) |
| MEDIUM | learning_resources | `ENUM_DRIFT` | res-136: resource_type 'Guide' not in contract enum ['Book', 'Course', 'Documentation', 'Lab', 'Tutorial'] (ARCHITECTURE.md section 4) |
| MEDIUM | student_profiles | `CONTRACT_COVERAGE` | No contradictory-claim profile (e.g. 'Expert ML' with zero ML projects) present, though ARCHITECTURE.md section 4 requires one |
| MEDIUM | student_profiles | `CONTRACT_COVERAGE` | No sparse profile detected by heuristic (<=2 skills and no projects) |
| LOW | skill_taxonomy | `TAXONOMY_ALIAS_SELF` | Alias equals canonical name for gRPC |
| LOW | skill_taxonomy | `TAXONOMY_ALIAS_SELF` | Alias equals canonical name for MLOps |
| LOW | skill_taxonomy | `TAXONOMY_ALIAS_SELF` | Alias equals canonical name for Arduino |
| LOW | skill_taxonomy | `TAXONOMY_ALIAS_SELF` | Alias equals canonical name for IoT Protocols |
| LOW | skill_taxonomy | `TAXONOMY_ALIAS_SELF` | Alias equals canonical name for MySQL |
| LOW | skill_taxonomy | `TAXONOMY_ALIAS_SELF` | Alias equals canonical name for PostgreSQL |
| LOW | skill_taxonomy | `TAXONOMY_ALIAS_SELF` | Alias equals canonical name for MongoDB |
| LOW | skill_taxonomy | `TAXONOMY_ALIAS_SELF` | Alias equals canonical name for Postman |
| LOW | skill_taxonomy | `TAXONOMY_ALIAS_SELF` | Alias equals canonical name for Unity |
| LOW | skill_taxonomy | `TAXONOMY_ALIAS_SELF` | Alias equals canonical name for Nmap |
| LOW | skill_taxonomy | `TAXONOMY_ALIAS_SELF` | Alias equals canonical name for Hashcat |
| LOW | skill_taxonomy | `TAXONOMY_ALIAS_SELF` | Alias equals canonical name for Keras |
| LOW | skill_taxonomy | `TAXONOMY_ALIAS_SELF` | Alias equals canonical name for Matplotlib |
| LOW | skill_taxonomy | `TAXONOMY_ALIAS_SELF` | Alias equals canonical name for UI/UX Design |
| LOW | skill_taxonomy | `TAXONOMY_ALIAS_SELF` | Alias equals canonical name for Game Development |
| LOW | skill_taxonomy | `TAXONOMY_ALIAS_SELF` | Alias equals canonical name for API Design |
| LOW | learning_resources | `DUPLICATE_TITLE_URL` | Same title+URL used by ['res-034', 'res-041'] (skills may legitimately differ) |
| LOW | learning_resources | `DUPLICATE_TITLE_URL` | Same title+URL used by ['res-099', 'res-102'] (skills may legitimately differ) |
| LOW | learning_resources | `DUPLICATE_TITLE_URL` | Same title+URL used by ['res-118', 'res-119'] (skills may legitimately differ) |
