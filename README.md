**Требования**:

* Python 3.12+
* Node.js 18+

**Установка зависимостей:**

```bash
poetry install
npm i -g @mermaid-js/mermaid-cli
```

**Подготовка:**

* Скопируйте `test/example.env` в `test/.env`
* Замените в `test/.env` переменные окружения на корректный API key и base url модели
* Подготовьте промпт в текстовом файле (пример есть в `test/task.txt`)
* Активируйте окружение:

```bash
poetry env activate
```

**Запуск:**

```bash
cd test
python3 main.py <путь к файлу с промптом>
```

Диаграмма появится в файле `test/diagram.png`. В случае ошибки создания диаграммы Mermaid-код будет сохранен в файл `test/diagram.mmd`. Можно указать другой путь к выходному файлу:

```bash
python3 main.py <путь к файлу с промптом> --output=<путь к выходному файлу>
```