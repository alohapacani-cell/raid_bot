# Публикация raid_bot на GitHub

## 0. Установите Git (если ещё нет)

Windows: https://git-scm.com/download/win  
После установки перезапустите терминал и проверьте:

```powershell
git --version
```

## 1. Что уже подготовлено в проекте

- `.gitignore` — исключает `venv/`, `__pycache__/`, `*.db`, `logs/`, `.env`, `data/backups/`
- `README.md` — описание для GitHub
- `.env.example` — шаблон без токена (будет в репозитории)

## 2. Проверить список файлов локально

```powershell
cd C:\Users\user\Projects\raid_bot
powershell -File scripts\git_files_report.ps1
```

## 3. Инициализация и первый коммит

```powershell
cd C:\Users\user\Projects\raid_bot
git init
git add .
git status
git commit -m "Initial commit: Lineage 2M Raid Tracker MVP"
```

Убедитесь в `git status`, что **нет** `.env`, `*.db`, `venv/`, `logs/*.log`.

## 4. Создать repository на GitHub (в браузере)

1. Откройте https://github.com/new  
2. **Repository name:** `raid_bot`  
3. **Description:** `Telegram Raid Tracker for Lineage 2M`  
4. Выберите **Public** или **Private**  
5. **Не** ставьте галочки:
   - ❌ Add a README file  
   - ❌ Add .gitignore  
   - ❌ Choose a license  
   (всё уже есть локально)  
6. Нажмите **Create repository**

## 5. Первый push

На странице нового репозитория выберите **「…or push an existing repository from the command line」** и выполните (подставьте свой логин):

```powershell
cd C:\Users\user\Projects\raid_bot
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/raid_bot.git
git push -u origin main
```

При запросе логина GitHub:

- **Username:** ваш логин GitHub  
- **Password:** используйте **Personal Access Token** (не пароль от аккаунта)  
  Создать: GitHub → Settings → Developer settings → Personal access tokens → Generate new token (scope: `repo`)

### SSH (альтернатива)

```powershell
git remote add origin git@github.com:YOUR_USERNAME/raid_bot.git
git push -u origin main
```

## 6. Безопасность

| Файл | В GitHub? |
|------|-----------|
| `.env` (токен) | ❌ Никогда |
| `.env.example` | ✅ Да |
| `data/*.db` | ❌ Нет |
| `data/bosses.json` | ✅ Да (игровые данные) |
| `venv/` | ❌ Нет |

Если токен случайно попал в коммит — сразу отзовите его в @BotFather и смените `BOT_TOKEN`.
