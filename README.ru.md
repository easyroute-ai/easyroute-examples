<p align="center"><img src="logo.png" alt="Логотип EasyRoute" width="96"></p>

# Примеры EasyRoute API

[English](README.md)

**EasyRoute — сервис выгодных ИИ-моделей**

Рабочие примеры на Python и TypeScript для [EasyRoute](https://easyroute.space/go/github), OpenAI-совместимого API-шлюза моделей ИИ. Используются официальные SDK OpenAI, адрес EasyRoute и опубликованный ID модели `deepseek-v4.1-flash`.

- Base URL: `https://api.easyroute.space/v1`
- API: Chat Completions
- [Документация API](https://easyroute.space/docs) · [Подключение SDK](https://easyroute.space/en/docs/sdk) · [Модели](https://easyroute.space/models) · [Тарифы](https://easyroute.space/pricing)

**Пример стандартной оплаты по потреблению (28 декабря 2026, UTC):** DeepSeek V4.1 Flash — $0,158349 за миллион входных и $0,633398 за миллион выходных токенов. Тариф «Без плана», без учёта подписки; [проверьте текущие цены](https://easyroute.space/en/pricing) перед запросами.

## Первый запрос

Потребуется Python 3.12+ или Node.js 22+ с npm. Клонируйте репозиторий и выполняйте команды из его корня.

**Реальные API-запросы оплачиваются с баланса.** Для обычного API/SDK выберите вариант «Без плана» на странице тарифов. Создайте отдельный ключ в [EasyRoute](https://easyroute.space/go/github) или в [приложении Telegram](https://t.me/easyroute24Bot?start=a_github). При проверке конкретной модели ограничьте разрешённые модели ключа. Храните ключ локально в менеджере секретов или переменной окружения, не добавляйте его в Git.

В Bash или zsh введите ключ без его отображения:

```sh
read -rs EASYROUTE_API_KEY
export EASYROUTE_API_KEY
export EASYROUTE_ALLOW_LIVE=YES
```

### Python

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python chat.py
```

### TypeScript

```sh
npm ci
npm run build
npm start
```

Оба клиента отправляют короткий синтетический запрос с ограничением 128 токенов на ответ и без автоматических повторов. Клиенты выводят текст и количество токенов по данным API, если оно доступно. Python дополнительно выводит стоимость по данным API (если её нет, unknown) в stderr до проверки; тайм-аут маршрутизации 25 секунд, SDK 30 секунд. Python не выводит текст без совпадения модели, причины завершения `stop` и непустого текста. При сбоях маршрутизация может выбрать другую модель; примеры прекращают работу, если ID в ответе отличается от запрошенного. Такая проверка не доказывает происхождение модели. Подробнее: [маршрутизация и выбор модели](https://easyroute.space/en/docs/models).

## Проверка без ключа и платных запросов

Установите зависимости (виртуальное окружение Python и `npm ci`/`build` для TypeScript), **не запускайте реальные запросы**, затем выполните:

```sh
python test_offline.py
```

Тест поднимает локальный mock-сервер с тестовым ключом, запускает оба настоящих клиента, проверяет запросы и обработку ответов. Проверяются несовпадение модели, ответ HTTP 429, запрет передачи настоящего ключа на локальный сервер, защита от случайного платного запроса и незнакомых адресов. Реальные ключи и запросы к EasyRoute не используются. Локальный mock не подтверждает доступность моделей или их качество.

### Приблизительная оценка стоимости токенов (Python)

[estimate_cost.py](estimate_cost.py) рассчитывает приблизительную стоимость по обычному API без подписки, а не фактическое списание. Используйте проверенные текущие тарифы за миллион токенов. Пример с условными данными:

```python
from estimate_cost import estimate_usd
usage = dict(prompt_tokens=100, cache_read_tokens=20, cache_write_tokens=10,
             completion_tokens=40)
rates = dict(input="1", cache_read="0.1", cache_write="1.5", output="2")
print(estimate_usd(usage, rates))  # приблизительно 0.000167 USD
```

Чтение и запись кэша не пересекаются и входят в число входных токенов. Выходные токены уже включают reasoning. Если счётчики или тариф для использованных токенов неизвестны, результат `None`; неверные счётчики отклоняются. Неизвестная стоимость не равна нулю.

## Пример автоматизации в n8n

[Черновик ответа поддержки для проверки человеком](N8N.md) на встроенных узлах n8n. [Скачать JSON сценария](easyroute-support-draft.n8n.json). Проверено на self-hosted n8n 2.50.20: импорт и экспорт через CLI, девять запусков на локальном mock-сервере (успех, несовпадение, неполный/отфильтрованный ответ, tool calls, отсутствие finish_reason, пустой ответ, ошибка API и неизвестная стоимость). Без платных запросов; только ручная проверка.

## Подключение IDE и инструментов командной строки

См. [инструкцию по настройке IDE](IDE.ru.md) ([English](IDE.md)) для подключения EasyRoute к совместимым инструментам разработки. Это руководство по конфигурации, а не заявление об официальном партнёрстве.

## Пример для Flowise от сообщества

[Классификация синтетических обращений поддержки в self-hosted Flowise](examples/flowise/README.ru.md) ([English](examples/flowise/README.md)); [JSON графа](examples/flowise/EasyRoute-support-triage.Chatflow.json), [статические проверки](examples/flowise/validate.py), [отчёт](examples/flowise/validation.txt). Три узла, без автоматических действий и ключей в файле. Структура графа проверена; импорт в запущенный Flowise и реальные API-запросы не проверялись. Проект Flowise [объявил о прекращении активной поддержки](https://github.com/FlowiseAI/Flowise/discussions/6727) 13 августа 2026 года и перестал принимать новые PR. Используйте только поддерживаемый self-hosted-экземпляр с обновлениями безопасности. Это независимый пример, не официальный коннектор.

## Языки и веб-фреймворки

| Язык | На чём сделано |
| --- | --- |
| [Go](examples/go/README.ru.md) | официальный SDK OpenAI |
| [PHP](examples/php/README.ru.md) | openai-php/client |
| [Laravel](examples/laravel/README.ru.md) | официальный Laravel AI SDK |
| [Rust](examples/rust/README.ru.md) | HTTP-запросы через reqwest |
| [Java](examples/java/README.ru.md) | официальный SDK OpenAI |
| [Spring Boot](examples/spring-boot/README.ru.md) | Spring AI |
| [C# / .NET](examples/dotnet/README.ru.md) | официальный SDK OpenAI |
| [Ruby](examples/ruby/README.ru.md) | официальный SDK OpenAI |

В каждом примере есть сроки ожидания, обработка ошибок и стоимость запроса. Тестам не нужен ключ, платных запросов они не делают: вместо живого API отвечает локальная замена.

## Дополнительные фреймворки

| Фреймворк | Проверка |
| --- | --- |
| [LangChain / LangGraph](examples/langchain/README.ru.md) | 10 локальных тестов SDK и графа; без реальных запросов |
| [LlamaIndex](examples/llamaindex/README.ru.md) | Локальные mock-тесты эмбеддингов и RAG; без оценки реального качества поиска |
| [Vercel AI SDK](examples/vercel-ai-sdk/README.ru.md) | 8 локальных тестов SDK, включая SSE; без реальных запросов |
| [OpenAI Agents SDK](examples/openai-agents/README.ru.md) | 6 локальных mock-тестов реального SDK; без генерации на API |
| [PydanticAI](examples/pydanticai/README.ru.md) | 8 локальных тестов SDK; структурированное извлечение, без реальных запросов |
| [Haystack](examples/haystack/README.ru.md) | 8 локальных тестов SDK; сводка изменений, без реальных запросов |

## Другие репозитории

| Проект | Статус |
| --- | --- |
| [Плагин Dify](https://github.com/easyroute-ai/easyroute-dify) | Исходники открыты; локальные тесты прошли; заявка в Marketplace не отправлена |
| [Интеграция Botpress](https://github.com/easyroute-ai/easyroute-botpress) | Открытые исходники preview, сборка и SDK/mock-тесты; нет развёртывания или публикации в Hub |
| [Интеграция Make](https://github.com/easyroute-ai/easyroute-make) | Открытые исходники preview, 10 локальных тестов; без заявления о публикации в Marketplace |
| [Community node n8n](https://github.com/easyroute-ai/n8n-nodes-easyroute) | Открытые исходники; lint/build и 4 runtime mock-теста; в npm не опубликован |

## Ссылки

- [EasyRoute](https://easyroute.space/go/github) / [приложение Telegram](https://t.me/easyroute24Bot?start=a_github)
- [SDK OpenAI для Python](https://github.com/openai/openai-python)
- [SDK OpenAI для Node.js/TypeScript](https://github.com/openai/openai-node)

## Лицензия

Оригинальный код примеров распространяется по [лицензии MIT](LICENSE). Сторонние зависимости сохраняют собственные лицензии. Логотип и фирменный знак EasyRoute не входят в лицензию MIT.
