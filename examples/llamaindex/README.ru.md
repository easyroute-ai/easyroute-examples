# EasyRoute и LlamaIndex — пример исходного кода

**EasyRoute — сервис выгодных ИИ-моделей.** [Тарифы](https://easyroute.space/en/pricing)


Пример RAG на Python с официальным SDK LlamaIndex: создаёт в памяти индекс из трёх вымышленных документов, получает векторы через EasyRoute, выбирает релевантный фрагмент и передаёт его вместе с вопросом чат-модели. Внешняя векторная БД и реальные клиентские данные не нужны.

## Проверка без ключа и расходов

Python 3.12:

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python test_offline.py
```

Тесты используют реальные классы LlamaIndex, но подменяют HTTP-ответы; сетевые соединения и DNS в тестах блокируются. Проверяются два запроса embeddings, один chat completion с найденным фрагментом, ID модели, лимит генерации, запрет реальных ключей в тестах, отсутствие повторных запросов при 429 и отклонение ответа с чужим ID модели. Синтетические векторы в тестах не являются бенчмарком качества.

## Реальный запрос (по желанию)

Живые запросы расходуют API-баланс EasyRoute: оплачиваются и входные токены для embeddings, и запрос к чат-модели. Сверьте [тарифы](https://easyroute.space/pricing), создайте отдельный ограниченный [ключ EasyRoute](https://easyroute.space/go/github_llamaindex) и отдельно согласуйте тестовый бюджет.

В Bash/Zsh введите ключ без отображения:

```sh
read -rs EASYROUTE_API_KEY
export EASYROUTE_API_KEY
export EASYROUTE_ALLOW_LIVE=YES
python rag.py
unset EASYROUTE_API_KEY EASYROUTE_ALLOW_LIVE
```

Пример использует фиксированный адрес `https://api.easyroute.space/v1`:
- `POST /v1/embeddings`, `text-embedding-3-small` (1536 измерений).
- `POST /v1/chat/completions`, `deepseek-v4.1-flash` (128 токенов в ответе).

Публичные тарифы на 28 декабря 2026 г., USD за 1 млн токенов, **без плана** для API: embeddings small $0.014395 за вход (выход не тарифицируется), embeddings large $0.095970 за вход; DeepSeek Flash $0.158349 за вход / $0.633398 за выход. Это опубликованная цена каталога, а не подтверждённые списания. Актуальные значения на [странице цен](https://easyroute.space/pricing) с выбранным «Без плана».

На публичном сайте подтверждены обе embedding-модели: `text-embedding-3-small` и `text-embedding-3-large` (3072 измерения). Если меняете модель, нужно пересоздать индекс; смешивать векторы разных моделей нельзя. Ограничение одного текста в документации — 8192 входных токена. В демонстрации для маленьких фрагментов используется консервативный подсчёт байтов UTF-8 без загрузки внешнего токенизатора; это не счётчик тарификации.

HTTP-клиент допускает только эти два пути, фиксированный HTTPS-хост, запрещает редиректы, проверяет ID модели, ограничивает время ожидания 30 секундами и не повторяет запрос автоматически. При ошибке CLI не выводит тело ответа сервера либо ключи. Проверка ID не доказывает происхождение модели. В тестах нет живого трафика; фактические цены, качество и происхождение модели на реальных вызовах не проверялись.

Не передавайте конфиденциальные или клиентские документы внешнему сервису без необходимых оснований, прав и согласования условий обработки данных.

## Источники

[EasyRoute: Embeddings](https://easyroute.space/docs/embeddings) · [Каталог](https://easyroute.space/models) · [LlamaIndex OpenAILike](https://developers.llamaindex.ai/python/framework-api-reference/llms/openai_like/) · [LlamaIndex OpenAILikeEmbedding](https://developers.llamaindex.ai/python/framework-api-reference/embeddings/openai_like/)

Код примера и документация: [MIT](LICENSE), Copyright (c) 2026 EasyRoute. Зависимости сохраняют собственные лицензии. Название, логотип и товарные знаки EasyRoute в MIT не входят.
