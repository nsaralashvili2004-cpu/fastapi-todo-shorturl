# Список задач и короткие ссылки

Два независимых HTTP-сервиса на FastAPI. Каждый при старте создаёт свою таблицу SQLite. Папка для базы задаётся переменной DATA_DIR. По умолчанию это data рядом с main.py.

## Запуск на Windows без Docker

Установите Python 3.14. Из корня проекта выполните в PowerShell:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python -m pip install -r todo_app/requirements.txt -r shorturl_app/requirements.txt
.\.venv\Scripts\python -m uvicorn main:app --app-dir todo_app --port 8000
```

Во втором окне PowerShell из той же папки запустите:

```powershell
.\.venv\Scripts\python -m uvicorn main:app --app-dir shorturl_app --port 8001
```

Откройте http://127.0.0.1:8000/docs и http://127.0.0.1:8001/docs. В Swagger UI раскройте нужный метод, нажмите **Try it out**, затем **Execute**. Для остановки нажмите Ctrl+C в каждом окне.

## Запуск через Docker

Остановите локальные процессы на портах 8000 и 8001, если они работают. Выполните команды из корня проекта:

```sh
docker build -t todo-service:latest todo_app
docker build -t shorturl-service:latest shorturl_app
docker volume create todo_data
docker volume create shorturl_data
docker run -d --name study-todo -p 127.0.0.1:8000:80 -v todo_data:/app/data todo-service:latest
docker run -d --name study-shorturl -p 127.0.0.1:8001:80 -v shorturl_data:/app/data shorturl-service:latest
```

Адреса документации те же. Внутри контейнера Uvicorn слушает порт 80. Именованные тома сохраняют файлы SQLite отдельно от контейнеров.

## Как проверить результат

1. В ToDo выполните POST /items с телом `{"title":"Прочитать задание"}`. Ответ 201 содержит id и completed=false. Откройте GET /items и GET /items/{item_id}, указав полученный id.
2. Передайте в PUT /items/{item_id} тело `{"title":"Прочитать задание","description":"Проверено","completed":true}`. Этот метод заменяет поля задачи целиком.
3. В сервисе ссылок выполните POST /shorten с телом `{"url":"https://example.org/lesson?id=4"}`. Скопируйте short_id. GET /stats/{short_id} вернёт исходный адрес. Откройте short_url в новой вкладке, чтобы увидеть перенаправление.
4. Для проверки томов выполните `docker restart study-todo study-shorturl`, дождитесь запуска и повторите GET по тем же идентификаторам. Затем DELETE /items/{item_id} должен вернуть 204, а повторное чтение удалённой задачи – 404.

## Подготовка образов к публикации

После просмотра проекта создайте два репозитория в Docker Hub. Замените YOUR_LOGIN своим логином. Публикация выполняется следующими командами:

```sh
docker login
docker tag todo-service:latest YOUR_LOGIN/todo-service:latest
docker tag shorturl-service:latest YOUR_LOGIN/shorturl-service:latest
docker push YOUR_LOGIN/todo-service:latest
docker push YOUR_LOGIN/shorturl-service:latest
```
