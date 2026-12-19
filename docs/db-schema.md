# Схема базы данных

Если вставить блок в `README.md` на GitHub, он отобразится как картинка.

```mermaid
erDiagram
    USER ||--|| PROFILE : "один профиль"
    USER ||--o{ RESUME : "создаёт"
    PROFILE ||--o{ EXPERIENCE : "содержит"
    EXPERIENCE ||--o{ ACHIEVEMENT : "содержит"
    PROFILE ||--o{ SKILL : "содержит"
    PROFILE ||--o{ PROJECT : "содержит"
    PROFILE ||--o{ EDUCATION : "содержит"
    RESUME ||--o{ RESUMEITEM : "состоит из"
    RESUMEITEM }o..o| EXPERIENCE : "ссылка item_type + item_id"
```

`ResumeItem` ссылается на записи опыта, навыков, проектов и образования одинаково, через пару
`item_type` + `item_id`; на схеме показана одна такая связь.
