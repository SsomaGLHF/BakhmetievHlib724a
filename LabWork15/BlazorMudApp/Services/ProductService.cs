using System.Net.Http.Json;
using BlazorMudApp.Models;

namespace BlazorMudApp.Services;

/// <summary>
/// Завантажує каталог виробів із wwwroot/sample-data/products.json.
/// Штучна затримка імітує звернення до віддаленого API, щоб було видно спінери.
/// </summary>
public class ProductService
{
    private readonly HttpClient _http;
    private List<Product>? _cache;

    public ProductService(HttpClient http) => _http = http;

    public async Task<IReadOnlyList<Product>> GetProductsAsync(int delayMs = 1500)
    {
        if (_cache is not null)
            return _cache;

        await Task.Delay(delayMs);
        _cache = await _http.GetFromJsonAsync<List<Product>>("sample-data/products.json") ?? [];
        return _cache;
    }

    public async Task<IReadOnlyList<string>> GetCategoriesAsync()
    {
        var products = await GetProductsAsync();
        return products.Select(p => p.Category).Distinct().OrderBy(c => c).ToList();
    }
}
