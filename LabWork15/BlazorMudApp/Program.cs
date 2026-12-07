using BlazorMudApp;
using BlazorMudApp.Services;
using Microsoft.AspNetCore.Components.Web;
using Microsoft.AspNetCore.Components.WebAssembly.Hosting;
using MudBlazor;
using MudBlazor.Services;

var builder = WebAssemblyHostBuilder.CreateDefault(args);
builder.RootComponents.Add<App>("#app");
builder.RootComponents.Add<HeadOutlet>("head::after");

builder.Services.AddScoped(sp => new HttpClient { BaseAddress = new Uri(builder.HostEnvironment.BaseAddress) });

// ЛР15: реєстрація сервісів MudBlazor (теми, діалоги, снекбари, поповери)
builder.Services.AddMudServices(config =>
{
    config.SnackbarConfiguration.PositionClass = Defaults.Classes.Position.BottomRight;
    config.SnackbarConfiguration.VisibleStateDuration = 3000;
});

// Сервіси застосунку: джерело даних каталогу та спільний стан кошика
builder.Services.AddScoped<ProductService>();
builder.Services.AddScoped<CartState>();

await builder.Build().RunAsync();
