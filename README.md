# Граф знаний по цене нефти (LangChain + Neo4j)

Экспериментальный пайплайн: новости → graph-документы от LLM → Neo4j (веса узлов из дельт цены) → офлайн-агрегаты и графики корреляций.

## Требования

- Python 3.10+
- Neo4j (см. `startneo4j.txt`)
- Ollama, например модель `llama3.1:8b`, для этапов с LLM

## Установка

```bash
pip install -r requirements.txt
cp .env.example .env   # по желанию: NEO4J_PASSWORD и др.
```

На Windows вместо `cp` можно скопировать `.env.example` в `.env` вручную.

## CLI (рекомендуется)

```bash
# Построить взвешенный граф в Neo4j
python -m cli build-graph --start 2018-01-01 --end 2020-01-01

# Экспорт graph JSON в CSV (стабильный json.dumps, разделитель ____)
python -m cli export-graphs --start 2020-01-01 --end 2022-01-01 --output data/graph_documents_export.csv

# Суммы весов соседей на заданной глубине (батч-запросы к Neo4j)
python -m cli analyze-deep-sums --direction left --depth 2 --output-sums deep_sums_2_left.csv

# props_sum.csv и price_impacts.csv для plot_data.py
python -m cli analyze-props --output-dir .
```

Запуск `python neo.py` без аргументов выполняет `analyze-deep-sums` с прежними значениями по умолчанию.

Параметр `--direction`: `left`, `right` или `both` — направление обхода рёбер при поиске соседей.

## Структура модулей

| Файл | Назначение |
|------|------------|
| `cli.py` | Команды argparse |
| `graph_build.py` | Загрузка через LLM, экспорт в CSV |
| `graph_analytics.py` | Deep sums, связка props и impacts |
| `neo4j_store.py` | Параметризованный и пакетный Cypher |
| `graph_models.py` | `GraphDocumentEnhanced` |
| `data_loaders.py` | Загрузка CSV |
| `utils.py` | Статьи, дельты, парсинг и сериализация JSON |
| `main.py` | Быстрый просмотр дельт по датам |
| `plot_data.py` | Корреляции и графики |
| `config.py` | Пути и настройки Neo4j из env |

## Данные

CSV в каталоге `data/`: новости, дельты цен, сохранённые graph-документы.

## Тесты

```bash
python -m pytest test.py -q
```

## Замечания

- Старые строки в CSV графов могут требовать `filter_graph_document_data`; новый экспорт использует `serialize_graph_document`.
- Учётные данные Neo4j по умолчанию для локальной разработки; в общей среде задайте переменные окружения (`NEO4J_URL`, `NEO4J_USERNAME`, `NEO4J_PASSWORD`).