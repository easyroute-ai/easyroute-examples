# EasyRoute в Continue и Cline

**EasyRoute — сервис выгодных ИИ-моделей.** [Тарифы](https://easyroute.space/en/pricing)

Пример обычного тарифа PAYG без подписки (29.12.2026, USD за 1 млн токенов): DeepSeek V4.1 Flash — $0.158349 вход / $0.633398 выход. [Актуальные тарифы](https://easyroute.space/en/pricing).


[English](IDE.md)

Независимые примеры подключения [EasyRoute](https://easyroute.space/go/github_ide) через OpenAI-совместимый API. Для обычного чата не нужна отдельная реализация провайдера. Это примеры сообщества, а не официальное партнёрство или встроенная интеграция.

| Настройка | Значение |
| --- | --- |
| Base URL | `https://api.easyroute.space/v1` |
| Endpoint чата | `/chat/completions` относительно Base URL |
| ID моделей | `deepseek-v4.1-flash`, `claude-sonnet-5-6` |
| Авторизация | Ваш собственный API-ключ EasyRoute |

Реальные запросы расходуют платный API-баланс. Создайте отдельный ключ в [EasyRoute](https://easyroute.space/go/github_ide) или [приложении Telegram](https://t.me/easyroute24Bot?start=a_github_ide), ограничьте список разрешённых моделей ключа. В [тарифах](https://easyroute.space/pricing) для обычного API выберите «Без плана». При отказах возможна замена модели: проверяйте фактически ответившую модель в логах EasyRoute. Сам ID в ответе не доказывает происхождение модели. Начинайте с безопасного синтетического кода или короткого чата, не отправляйте конфиденциальные проекты. Не включайте автоматические изменения файлов и выполнение команд.

## Continue (VS Code / JetBrains)

1. Установите официальное расширение Continue. В меню локальных конфигураций откройте `~/.continue/config.yaml` (на Windows: `%USERPROFILE%\\.continue\\config.yaml`). Сохраните резервную копию и добавьте модели из примера, не удаляя свои настройки.
2. Используйте [continue.easyroute.yaml](continue.easyroute.yaml): встроенный провайдер `openai`, собственный `apiBase`, два точных ID моделей. Включена только роль `chat`. Контекст 65 536 и максимум ответа 2 048 токенов — консервативные настройки примера, а не пределы самих моделей.
3. В приватном `~/.continue/.env` задайте `EASYROUTE_API_KEY=<ваш ключ>` локально. Защитите файл, не коммитьте его. Расширение IDE не получает автоматически переменные, заданные через `export` в терминале; в CLI переменные окружения поддерживаются. Публичный YAML содержит только ссылку `${{ secrets.EASYROUTE_API_KEY }}`.
4. При необходимости перезагрузите IDE, выберите нужную модель и отправьте короткий запрос в Chat. Проверьте расход и ответ в EasyRoute. Работа инструментов агента, изображений, редактирования и автодополнения на реальном API не проверялась.

Источники: [OpenAI-совместимая настройка Continue](https://docs.continue.dev/customize/model-providers/top-level/openai), [схема config.yaml](https://docs.continue.dev/reference), [секреты](https://docs.continue.dev/faqs#managing-local-secrets-and-environment-variables).

## Cline (ручная настройка)

1. Откройте Settings → **OpenAI Compatible** (не официальный OpenAI). Введите Base URL и один из точных ID выше. [cline.easyroute.example.json](cline.easyroute.example.json) — справка по полям, не файл импорта настроек Cline.
2. Введите свой ключ в поле API Key программы. Не сохраняйте его в репозитории. Отключите Azure identity authentication; установите небольшой лимит ответа (например, 2 048) и контекста (65 536). Отключите автоматическое одобрение действий и начните с Plan-режима и безопасного запроса. В некоторых версиях Plan и Act имеют собственные настройки, выбирайте их осознанно.
3. Проверьте ответ, расход и фактически ответившую модель в EasyRoute. Работа инструментов и реальное редактирование кода не тестировались.

Источник: [OpenAI Compatible в Cline](https://docs.cline.bot/provider-config/openai-compatible).

### Дополнительный именованный провайдер (экспериментальный SDK/поддержка плагинов)

[cline-easyroute-provider.ts](cline-easyroute-provider.ts) регистрирует `easyroute-example` и две модели через документированный plugin API `registerProvider`. Секрет `EASYROUTE_API_KEY` получается только из локального окружения/хранилища провайдера. Метаданные цен — снимок опубликованных стандартных PAYG-тарифов от 28 декабря 2026, не гарантия итогового списания; при изменении каталога обновите их. Максимальные лимиты модели — не бюджет запроса.

Перед установкой исполняемого плагина изучите код. В релизах Cline с поддержкой provider plugins документирована локальная установка:

```sh
cline plugin install ./cline-easyroute-provider.ts --cwd .
```

Установите секрет локально и выберите новый провайдер, если ваша версия Cline показывает его. Плагин проверен компилятором и выпущенным SDK; установка через CLI и отображение в графическом интерфейсе не проверялись. Если плагины провайдеров не поддерживаются, используйте ручную настройку выше. Присутствие в официальном каталоге не заявляется.

Источники: [плагины Cline](https://github.com/cline/cline/tree/main/sdk/examples/plugins), [SDK Cline](https://github.com/cline/cline/blob/main/docs/sdk/model-providers.mdx).

## Проверка локально без оплаты

Проверено с Node.js 24.24.0, `@continuedev/config-yaml` 1.42.0, `@continuedev/openai-adapters` 1.37.0, `@cline/core` / `@cline/llms` 0.2.3, TypeScript 7.1.2. Команды установки тестовых зависимостей и запуска теста находятся в [английской версии](IDE.md#offline-validation-no-paid-inference).

Тест [test_ide_local.mjs](test_ide_local.mjs) проверяет YAML официальной схемой Continue, регистрацию провайдера Cline и запускает реальные SDK-адаптеры для двух моделей через локальный SSE mock. Все четыре запроса прошли с правильными ID, путями и тестовым заголовком авторизации. В тесте не использовались ключи EasyRoute, платные запросы или графические интерфейсы; Cline mock-fetch запрещает обращения за пределы localhost.

[Документация EasyRoute](https://easyroute.space/en/docs) · [модели](https://easyroute.space/models) · [маршрутизация](https://easyroute.space/en/docs/models). Оригинальный код примеров распространяется по MIT; зависимости сохраняют свои лицензии, а фирменный знак EasyRoute не входит в лицензию MIT.
