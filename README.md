# Групповые сборы

Django REST API для ведения групповых сборов. Сервис хранит записи о взносах в рублях. Деньги через API не переводятся.

## Запуск

В каталоге проекта выполните команды в PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py runserver
```

Для проверки удобно создать второго пользователя и заполнить имя и фамилию в [админке](http://127.0.0.1:8000/admin/). Откройте [API](http://127.0.0.1:8000/api/) и войдите через ссылку **Log in**. Для запросов из программы можно получить JWT и передавать `Authorization: Bearer <access>`. Если токены должны переживать перезапуск, установите приватный `DJANGO_SECRET_KEY` в окружении.

## Маршруты

| Метод и адрес | Назначение |
| --- | --- |
| `GET /api/collections/` | Список сборов |
| `POST /api/collections/` | Создать сбор |
| `GET /api/collections/{id}/` | Карточка сбора с лентой взносов |
| `PUT /api/collections/{id}/` или `PATCH /api/collections/{id}/` | Изменить сбор |
| `DELETE /api/collections/{id}/` | Удалить сбор и его взносы |
| `GET /api/payments/?collect={id}` | Список взносов по сбору |
| `POST /api/payments/` | Добавить взнос |
| `GET /api/payments/{id}/` | Получить взнос |
| `PUT /api/payments/{id}/` или `PATCH /api/payments/{id}/` | Изменить взнос |
| `DELETE /api/payments/{id}/` | Удалить взнос |
| `POST /api/token/` | Получить токены по `username` и `password` |
| `POST /api/token/refresh/` | Получить новый токен доступа по `refresh` |

Сбор создаётся из полей `title`, `occasion`, `description`, `target_amount`, `cover` и `ends_at`. Передавайте обложку в запросе `multipart/form-data`, а дату завершения в формате ISO 8601. Поводы имеют значения `birthday`, `wedding`, `gift` и `other`. Пустая цель в форме или `null` в JSON означает сбор без верхней границы.

Пример тела запроса для взноса:

```json
{"collect": 1, "amount": "250.00"}
```

Автор сбора и участник взноса определяются по аккаунту текущего пользователя. Списки и лента доступны для чтения. Редактировать или удалять запись может её автор либо администратор. После срока завершения новые взносы отклоняются. Итоговая сумма и число уникальных участников рассчитываются по текущим записям. В ленте показываются сумма, дата и время и имя участника из его учётной записи.

Для проверки запустите `python manage.py test` в окружении проекта.
