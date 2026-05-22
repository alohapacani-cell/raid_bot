# Lineage 2M — Telegram Raid Tracker Bot

Telegram-бот для отслеживания респов боссов, волн, ивентов и авто-панели.

**Стек:** Python 3.11+, aiogram 3, SQLite, JSON

## Быстрый старт

```bash
git clone https://github.com/YOUR_USERNAME/raid_bot.git
cd raid_bot
python -m venv venv

# Windows
venv\Scripts\activate
# Linux / macOS
source venv/bin/activate

pip install -r requirements.txt
copy .env.example .env   # Windows
# cp .env.example .env   # Linux/macOS
```

Заполните `.env` (токен **не** хранится в репозитории):

```env
BOT_TOKEN=your_token_from_BotFather
ADMIN_IDS=your_telegram_user_id
LOG_LEVEL=INFO
DEV_MODE=false
MVP_MODE=true
ENABLE_NOTIFICATIONS=true
DATABASE_PATH=data
BOSS_IMPORT_ON_START=false
```

```bash
python bot.py
```

## Команды MVP

| Команда | Описание |
|---------|----------|
| `/start` | Главное меню |
| `/list` | Боссы и респы (сортировка) |
| `/track qa 22:00` | Отметить убийство (id / alias / имя) |
| `/panel` | Авто-обновляемая панель |
| `/find queen` | Поиск босса |

## Структура

```
raid_bot/
├── bot.py              # Точка входа
├── config.py
├── handlers/           # Telegram UI (Router)
├── services/           # Бизнес-логика
├── database/           # SQLite + bosses.json
├── data/               # bosses.json, import packs (без *.db в git)
├── scripts/            # import_bosses.py, mvp_e2e_test.py
└── requirements.txt
```

## Локальные данные (не в git)

После первого запуска создаются локально:

- `data/*.db` — SQLite
- `logs/` — логи
- `data/backups/` — автобэкапы

## Проверка без Telegram

```bash
python scripts/mvp_e2e_test.py
```

## Импорт боссов

```bash
python scripts/import_bosses.py --manifest
```

См. `data/import/README.md` и `data/bosses.schema.json`.

## Лицензия

MIT (или укажите свою)
