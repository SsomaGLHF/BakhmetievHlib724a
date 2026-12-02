# ЛР13 — DTO та AutoMapper (варіант 2: керування замовленнями)

ASP.NET Core Web API (.NET 8) для керування замовленнями з використанням DTO та AutoMapper.

- `Order` містить повний список продуктів, `OrderDto` передає лише їх ідентифікатори (`ProductIds`).
- Окремі DTO для створення та оновлення (`CreateOrderDto`, `UpdateOrderDto`): Id, дату та суму формує сервер.
- `MappingProfile` (AutoMapper 16.3.0), CRUD-контролер `api/orders`, каталог `api/products`, помилки у форматі ProblemDetails.
- 14 модульних тестів xUnit.

## Запуск

```
dotnet test
dotnet run --project src/OrdersManagement.API --launch-profile http
```

Swagger UI: http://localhost:5108/swagger. Запити для перевірки — `src/OrdersManagement.API/OrdersManagement.API.http`.

Звіт: `ЛР13 ПЗСК Бахметьєв ГД.docx`.
