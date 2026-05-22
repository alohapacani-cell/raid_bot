# OCR Layer (future)

Planned flow:

1. User sends screenshot to bot
2. `ParserService.parse_image()` calls OCR in this package
3. Bot shows confirm UI with detected boss and time
4. On confirm — `RespawnService.track_kill_at()`

Hook in `handlers/ocr.py` when implementing.
