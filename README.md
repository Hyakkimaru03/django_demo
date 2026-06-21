# Blog API

Асинхронный REST API для блог-платформы: посты, древовидные комментарии, лайки,
OAuth-авторизация через Google и GitHub, фильтрация и сортировка, документация
OpenAPI/Swagger.

---

## 1. Описание проекта

### Цель
Бэкенд блог-платформы с REST API, где пользователи входят через соцсети,
публикуют посты, комментируют и отвечают на комментарии, ставят лайки, а контент
можно фильтровать и сортировать.

### Функциональность
- **Авторизация** через OAuth (Google / GitHub), JWT-токены (доступа + обновления).
- **Посты:** создание, просмотр всех и одного, редактирование и удаление — только
  своих.
- **Комментарии:** комментирование постов и ответы на чужие комментарии
  (древовидность через `parent_id`); редактирование/удаление — только своих.
- **Лайки:** на посты и на комментарии (идемпотентно, один лайк на пользователя).
- **Права доступа:** аноним читает; авторизованный создаёт; изменять/удалять можно
  только своё.
- **Фильтрация** (django-filter): по автору и дате создания.
- **Сортировка:** по дате создания, количеству лайков, количеству комментариев,
  названию.
- **Django Admin:** все модели зарегистрированы.
- **Swagger/OpenAPI:** полная документация с примерами на `/api/docs/`.

---

## 2. Технологии

| Назначение | Инструмент |
|---|---|
| Язык | Python 3.13 |
| Фреймворк | Django 5.2 LTS |
| API-слой | Django REST Framework 3.17 + **adrf** (async views/serializers/viewsets) |
| Аутентификация | django-allauth (Google/GitHub OAuth) + djangorestframework-simplejwt (JWT) |
| СУБД / драйвер | PostgreSQL 18 + psycopg 3 |
| Документация API | drf-spectacular (+ sidecar для офлайн-ассетов Swagger UI) |
| Фильтрация | django-filter |
| Пакеты / окружение | uv |
| Линтер / форматтер | Ruff |
| Хуки качества | pre-commit |
| Тесты | pytest + pytest-django (+ pytest-asyncio) |
| Контейнеризация | Docker + Docker Compose |
| Прод-сервер | Gunicorn + Uvicorn workers (ASGI) за Nginx |

Полный список зависимостей — в [`pyproject.toml`](pyproject.toml) и зафиксирован в
`uv.lock`.

---

## 3. Установка и запуск

### Вариант A. Docker Compose (рекомендуется)

Поднимает весь стек: PostgreSQL 18, приложение на ASGI и Nginx.

```bash
cp .env.example .env
# отредактируйте .env: как минимум задайте SECRET_KEY (см. ниже) и,
# при необходимости, OAuth-ключи Google/GitHub

docker compose up -d --build
```

API будет доступен на `http://localhost:8000/` (Nginx → приложение).
Миграции и `collectstatic` выполняются автоматически при старте контейнера
(см. [`docker/entrypoint.sh`](docker/entrypoint.sh)).

Создать суперпользователя (для входа в админку и быстрой выдачи JWT без OAuth):

```bash
docker compose exec app python manage.py createsuperuser
```

> Если порт `8000` или `5432` уже заняты, задайте в `.env` переменные
> `WEB_PORT` и `DB_PORT` (например `WEB_PORT=8085`, `DB_PORT=5442`).

### Вариант B. Локально через uv

Нужны установленный [uv](https://docs.astral.sh/uv/) и запущенный PostgreSQL
(можно поднять только БД: `docker compose up -d db`).

```bash
cp .env.example .env          # задайте SECRET_KEY и DATABASE_URL
uv sync                        # создаст .venv с Python 3.13 и зависимостями

uv run python src/manage.py migrate
uv run python src/manage.py createsuperuser
uv run python src/manage.py runserver
```

Сгенерировать `SECRET_KEY`:

```bash
uv run python -c "from django.core.management.utils import get_random_secret_key as k; print(k())"
```

### Полезные команды

```bash
uv run pytest                                  # тесты
uv run ruff format . && uv run ruff check .    # формат + линт
uv run pre-commit run --all-files              # все хуки
uv run python src/manage.py spectacular --file schema.yaml --validate  # проверить OpenAPI
```

---

## 4. Переменные окружения

Секреты не коммитятся: в репозитории только [`.env.example`](.env.example).
Пример (`.env`):

```dotenv
SECRET_KEY=your-secret-key
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
DJANGO_SETTINGS_MODULE=config.settings.local

DATABASE_URL=postgres://blog:blog@localhost:5432/blog
POSTGRES_DB=blog
POSTGRES_USER=blog
POSTGRES_PASSWORD=blog

GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
GITHUB_CLIENT_ID=
GITHUB_CLIENT_SECRET=
```

### Настройка OAuth-приложений
URL ниже используют порт по умолчанию `8000`. Если вы задали `WEB_PORT` (или
запускаете на другом порту), подставьте свой порт — callback должен точно
совпадать с адресом приложения.
- **Google:** [Google Cloud Console](https://console.cloud.google.com/apis/credentials) →
  OAuth client ID. Authorized redirect URI:
  `http://localhost:8000/accounts/google/login/callback/`.
- **GitHub:** [Developer settings](https://github.com/settings/developers) →
  OAuth App. Authorization callback URL:
  `http://localhost:8000/accounts/github/login/callback/`.

Ключи задаются в `.env`; приложения allauth конфигурируются из настроек (заводить
`SocialApp` в админке не нужно).

---

## 5. Аутентификация (как получить токен)

Вход — через OAuth-редирект allauth, на выходе пара JWT (simplejwt). Токен
выдаётся на **`POST /api/v1/auth/jwt/`** (POST, а не GET, — чтобы работала
CSRF-защита сессии: токен это креденшл).

1. Откройте `http://localhost:8000/accounts/google/login/`
   (или `.../github/login/`) и пройдите OAuth.
2. После входа вас перебросит на страницу `/api/v1/auth/post-login/`, которая сама
   запросит токен (POST с CSRF) и покажет пару `{"access": ..., "refresh": ...}`.
3. Используйте `Authorization: Bearer <access>` для защищённых запросов.
4. Обновление токена — `POST /api/v1/auth/token/refresh/`; выход/отзыв —
   `POST /api/v1/auth/token/blacklist/` (передать `refresh`).

> Быстрая проверка без OAuth: создайте суперпользователя, войдите в `/admin/`,
> затем откройте `/api/v1/auth/post-login/` — страница покажет JWT вашей сессии.

### Проверка реального входа через Google/GitHub
1. Заведите OAuth-приложение и пропишите callback (см. §4):
   `http://localhost:8000/accounts/<provider>/login/callback/`.
2. Впишите ключи в `.env` и пересоздайте контейнер приложения:
   `docker compose up -d app` (переменные окружения подхватятся без пересборки).
3. Откройте `http://localhost:8000/accounts/github/login/` (или `.../google/...`),
   подтвердите доступ у провайдера — после редиректа окажетесь на
   `/api/v1/auth/post-login/` с парой JWT.
4. Что проверить: пользователь появился в `/admin/` → Users, связь — в
   Social accounts; `GET /api/v1/auth/me/` с полученным токеном возвращает вас.

> Проще всего тестировать через **GitHub** (минимум настройки). Для Google нужно
> сконфигурировать OAuth consent screen и добавить себя в test users.

---

## 6. Эндпоинты

Базовый префикс — `/api/v1/`.

| Метод | Путь | Доступ | Описание |
|---|---|---|---|
| GET | `/auth/me/` | авторизованный | Текущий пользователь |
| GET | `/auth/post-login/` | сессия | Страница после OAuth: показывает JWT сессии |
| POST | `/auth/jwt/` | сессия | Выдать JWT для вошедшего пользователя |
| POST | `/auth/token/refresh/` | — | Обновить access-токен |
| POST | `/auth/token/verify/` | — | Проверить токен |
| POST | `/auth/token/blacklist/` | — | Отозвать refresh-токен (logout) |
| GET | `/posts/` | все | Список постов (фильтры, сортировка, пагинация) |
| POST | `/posts/` | авторизованный | Создать пост |
| GET | `/posts/{id}/` | все | Один пост |
| PATCH | `/posts/{id}/` | автор | Изменить свой пост |
| DELETE | `/posts/{id}/` | автор | Удалить свой пост |
| POST/DELETE | `/posts/{id}/like/` | авторизованный | Лайк / снять лайк |
| GET | `/comments/` | все | Список комментариев |
| POST | `/comments/` | авторизованный | Комментарий или ответ (`parent_id`) |
| GET | `/comments/{id}/` | все | Один комментарий |
| PATCH | `/comments/{id}/` | автор | Изменить свой комментарий |
| DELETE | `/comments/{id}/` | автор | Удалить свой комментарий |
| POST/DELETE | `/comments/{id}/like/` | авторизованный | Лайк / снять лайк |

### Фильтрация и сортировка (`/posts/`)
- Фильтры: `author_id` (по id автора), `created_after` / `created_before`
  (диапазон по дате, обе границы включают весь день; «за один день X» —
  `created_after=X&created_before=X`). Поиск: `search` (подстрока по заголовку и тексту).
- Сортировка: `?ordering=` по `created_at`, `likes_count`, `comments_count`,
  `title` (с префиксом `-` — по убыванию). Пример:
  `/api/v1/posts/?author_id=1&ordering=-likes_count`.
- Пагинация: `limit` / `offset` (по умолчанию `limit=10`, максимум 100). Ответ:
  `{ "limit", "offset", "total", "data": [...] }`.

---

## 7. Swagger / OpenAPI

- **Swagger UI:** http://localhost:8000/api/docs/
- ReDoc: http://localhost:8000/api/redoc/
- Сырая схема OpenAPI 3: http://localhost:8000/api/schema/

Документация содержит все эндпоинты, схемы запросов/ответов, примеры и
параметры фильтрации/сортировки.

---

## 8. Архитектура

Слоистая структура поверх DRF (вертикальные модули-приложения):

```
src/
├── config/            # настройки (base/local/prod/test), urls, asgi/wsgi
│   └── schema.py      # AutoSchema, обучающая drf-spectacular async-экшенам adrf
└── apps/
    ├── accounts/      # кастомная модель User, мост allauth-сессия → JWT
    └── blog/
        ├── models.py       # Post, Comment, Like (GenericForeignKey)
        ├── selectors.py    # чтение: аннотированные queryset'ы (CQRS-read)
        ├── services.py     # запись: бизнес-логика в транзакции (CQRS-write)
        ├── permissions.py  # IsAuthorOrReadOnly
        ├── filters.py      # django-filter FilterSet'ы
        ├── serializers.py  # adrf-сериализаторы
        ├── views.py        # тонкие async-вьюсеты (adrf)
        └── admin.py
tests/                 # pytest + pytest-django
```

Принципы: вьюхи тонкие; чтение — в `selectors`, запись/бизнес-логика — в
`services` (в `transaction.atomic`); права — в `permissions`; никакой
бизнес-логики в сериализаторах и сигналах.

### Заметки по async (adrf)
- Слой представлений асинхронный (`adrf` поверх DRF). Синхронные классы
  (JWT-аутентификация, django-filter, DRF-пермишены) adrf исполняет в пуле
  потоков через `sync_to_async`.
- Транзакций в async ORM пока нет — запись обёрнута в `sync_to_async` с обычным
  `transaction.atomic` (см. `services.py`), а `CONN_MAX_AGE=0`.
- drf-spectacular не знает про adrf «из коробки»: list-эндпоинты определяются по
  имени экшена. `config/schema.py` нормализует `a`-префиксные экшены, чтобы
  схема (массивы, пагинация, фильтры) строилась корректно.

---

## 9. Тесты

В Docker (ничего на хосте ставить не нужно — БД доступна как сервис `db`):

```bash
docker compose run --rm test
```

Или локально через uv:

```bash
docker compose up -d db      # или используйте свой PostgreSQL
uv run pytest
```

Покрыто: права доступа, CRUD постов и комментариев, ответы на комментарии и
валидация, лайки/анлайки постов и комментариев, фильтрация и сортировка,
пагинация, выдача и обновление JWT.
