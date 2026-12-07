# ЛР14 — MVC-додатки. Scaffolding

ASP.NET Core MVC (.NET 8) додаток «QuizApp» — збірка логічних задач з індивідуальними обліковими записами (ASP.NET Core Identity).

- Модель `Quiztask` (запитання, відповідь, автор), контролер `QuiztasksController` і представлення згенеровано Scaffolding (MVC Controller with views, using Entity Framework).
- База даних SQL Server LocalDB, міграції `init` та `AddOwner`.
- Пункти меню Quiz та Search, пошук задач за фразою (`ShowSearchForm` / `ShowSearchResults`).
- Відповідь прихована у списку (видно лише в Details), показано автора задачі.
- Створення, редагування та видалення — лише для авторизованих користувачів (`[Authorize]`).
- Власні стилі у `wwwroot/css/site.css`.

## Запуск

```
cd QuizApp
dotnet ef database update
dotnet run --launch-profile http
```

Додаток: http://localhost:5249. Для створення задач зареєструйтеся (Register) і підтвердіть обліковий запис за посиланням на сторінці підтвердження.

Звіт: `ЛР14 ПЗСК Бахметьєв ГД.docx`.
