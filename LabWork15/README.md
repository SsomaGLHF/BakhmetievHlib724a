# ЛР15 — Компоненти Blazor. MudBlazor

Blazor WebAssembly Standalone (.NET 8) додаток «BlazorMudApp» для маркетплейсу рукодільників (варіант 2) з бібліотекою компонентів MudBlazor.

- MudBlazor підключено через NuGet, `AddMudServices()` у `Program.cs`, стилі та скрипт у `wwwroot/index.html`.
- Власний компонент `Components/CustomSpinner.razor` (параметри `Color`, `Size`, `Text`) і готовий `MudProgressCircular` на головній сторінці.
- Власні компоненти `ProductCard` (EventCallback), `CategoryFilter` (`@bind-Selected`), `StatCard`.
- Каталог виробів (`MudCard`, `MudChip`, `MudRating`, пошук, фільтр), таблиця `MudTable` із сортуванням і пагінацією, кошик.
- Спільний стан кошика — сервіс `CartState` з подією `OnChange` (лічильник `MudBadge` у шапці).
- Світла/темна тема через `MudThemeProvider`.

## Запуск

```
cd BlazorMudApp
dotnet run --launch-profile http
```

Додаток: http://localhost:5094.

Звіт: `ЛР15 ПЗСК Бахметьєв ГД.docx`.
