# Entity-relationship diagram

Matches `backend/app/models.py` and the Alembic migration. Render with any Mermaid viewer (GitHub, VS Code preview).

```mermaid
erDiagram
    USERS {
        int id PK
        string email UK
        string password_hash
        string role "admin | analyst"
        datetime created_at
    }
    PROJECTS {
        int id PK
        string name
        string sector "road, school, water, health, energy, bridge"
        string region
        float budget
        date planned_start
        date planned_end
        int change_orders
        int funding_delay_days
        string status "planned, active, completed, cancelled"
        date actual_end "outcome, never a feature"
        float actual_cost "outcome, never a feature"
    }
    CONTRACTS {
        int id PK
        int project_id FK
        string contractor
        float value
        date signed_date
    }
    MILESTONES {
        int id PK
        int project_id FK
        string name
        date planned_date
        date actual_date
    }
    PREDICTIONS {
        int id PK
        int project_id FK
        string kind "delay | cost"
        float score
        string band "Low | Medium | High"
        json reasons "top SHAP contributions"
        string model_version
        datetime created_at
    }

    PROJECTS ||--o{ CONTRACTS : has
    PROJECTS ||--o{ MILESTONES : has
    PROJECTS ||--o{ PREDICTIONS : scored_by
```

Notes
- `projects` has a unique constraint on (name, region, planned_start), which is the duplicate rule.
- Child tables cascade on project delete.
- `users` is standalone: role is a column, not a separate table, because there are only two fixed roles.
