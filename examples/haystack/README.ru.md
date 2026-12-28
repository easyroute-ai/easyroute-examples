# EasyRoute + Haystack: release-note digest

[English](README.md) · [К примерам](../../README.ru.md)

**EasyRoute — сервис выгодных ИИ-моделей**

Настоящий пайплайн Haystack из ChatPromptBuilder и OpenAIChatGenerator формирует сводку вымышленных изменений для продуктового менеджера. Нет поиска, внешнего хранилища, запроса эмбеддингов или отправки сообщений. Перед использованием сводка проверяется человеком.

- API: `https://api.easyroute.space/v1` (Chat Completions)
- Model: `deepseek-v4.1-flash`

- Лимит: один запрос, до 250 выходных токенов, без повторов и вызовов инструментов.

## Локальный тест без списаний

Выполните в этой папке, Python 3.12:

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python test_offline.py
```

**Проверено 28.12.2026:** все 8 локальных тестов прошли с haystack-ai 3.6.0, OpenAI Python SDK 3.76.1 и HTTPX 0.29.0. Реальные классы SDK работают через mock transport, сетевые соединения и DNS заблокированы. Проверены корректный результат, некорректный/пустой ответ, подмена ID в ответе, обрыв по лимиту, HTTP 429, редирект, явное разрешение на реальный запрос и отсутствие настоящего ключа в mock. Сверяются URL, авторизация, модель, лимит и отсутствие инструментов. Реальных запросов и списаний не было. Тест не проверяет качество, доступность, фактический биллинг или происхождение модели.

## Необязательный платный тест

Реальный запрос **расходует баланс API**. Создайте отдельный ключ EasyRoute (ссылка регистрации: https://easyroute.space/go/github_haystack), ограничьте доступ одной моделью, не передавайте ключ. Telegram-приложение: https://t.me/easyroute24Bot?start=a_github_haystack. Для обычного API выберите «Без плана» на [странице тарифов](https://easyroute.space/en/pricing), а не Ultra.

По [публичному каталогу](https://easyroute.space/en/models) на 28.12.2026 UTC стоимость DeepSeek V4.1 Flash составляет **$0.158349 за миллион входных / $0.633398 за миллион выходных токенов**. Пример: 1 000 некэшированных входных + 250 выходных ≈ $0.000317. Это расчёт, не фактическое списание или гарантированный тариф.

```sh
read -rs EASYROUTE_API_KEY
export EASYROUTE_API_KEY
export EASYROUTE_ALLOW_LIVE=YES
python digest.py
unset EASYROUTE_API_KEY EASYROUTE_ALLOW_LIVE
```

На входе только вымышленные данные. Пример проверяет ID модели в ответе и нормальное завершение. ID не доказывает происхождение модели: EasyRoute документирует маршрутизацию с резервными вариантами. Клиент обращается к фиксированному адресу API, не использует прокси окружения и редиректы; mock не читает настоящий ключ.

## Документация

[ChatPromptBuilder](https://docs.haystack.deepset.ai/docs/chatpromptbuilder) · [OpenAIChatGenerator](https://docs.haystack.deepset.ai/docs/openaichatgenerator) · [OpenAITextEmbedder reference](https://docs.haystack.deepset.ai/reference/embedders-api)

[Документация EasyRoute](https://easyroute.space/en/docs) · [Каталог](https://easyroute.space/en/models) · [Тарифы](https://easyroute.space/en/pricing)

Независимый пример интеграции, не официальное партнёрство или включение в список провайдеров фреймворка. Оригинальный код примера распространяется по MIT согласно [LICENSE](../../LICENSE); зависимости сохраняют свои лицензии, фирменный знак EasyRoute не входит в лицензию MIT.
