# Import packs

Положите сюда JSON-файлы с боссами и добавьте путь в `data/bosses.manifest.json`.

## Форматы

**Плоский** (удобно для ручного редактирования):

```json
{
  "101": {
    "name": "Boss Name",
    "category": "field",
    "region": "global",
    "respawn_hours": 6,
    "chance": 33,
    "aliases": ["bn", "boss"]
  }
}
```

**Обёрнутый** (рекомендуется для больших паков):

```json
{
  "meta": { "pack": "field_eu", "schema_version": 1 },
  "bosses": { "101": { "...": "..." } }
}
```

## Категории

`field` | `world` | `dungeon` | `toi` | `event` | `epic`

## Режимы импорта (manifest `mode`)

| Режим | Поведение |
|-------|-----------|
| `merge` | Только новые id (по умолчанию) |
| `overwrite` | Заменить существующие id |
| `fill_missing` | Дополнить пустые поля у существующих |

## CLI

```bash
python scripts/import_bosses.py
python scripts/import_bosses.py --file import/field_bosses.json --mode merge
```

## Бот

`/importbosses` — ADMIN, импорт по manifest  
`/find queen` — поиск (alias, partial name)  
`/bosscache` — статистика кеша и индекса
