using BlazorApiServer.Models;
using Microsoft.AspNetCore.Mvc;

namespace BlazorApiServer.Controllers;

[Route("api/[controller]")]
[ApiController]
public class ProductsController : ControllerBase
{
    private static readonly Product[] Products =
    [
        new(1, "Глечик з петриківським розписом", "Кераміка", "Олена Коваль", 850, 4, true),
        new(2, "Набір чашок \"Ранок\" (2 шт.)", "Кераміка", "Олена Коваль", 1200, 3, true),
        new(3, "Обробна дошка з горіха", "Дерево", "Андрій Мельник", 950, 5, false),
        new(4, "Дерев'яний конструктор для дітей", "Дерево", "Андрій Мельник", 1450, 0, false),
        new(5, "В'язаний светр \"Карпати\"", "Текстиль", "Ірина Бондар", 2800, 2, true),
        new(6, "Лляна скатертина з вишивкою", "Текстиль", "Ірина Бондар", 1900, 4, true)
    ];

    // GET api/products?category=Дерево
    [HttpGet]
    public IEnumerable<Product> Get([FromQuery] string? category) =>
        string.IsNullOrWhiteSpace(category)
            ? Products
            : Products.Where(p => p.Category.Equals(category, StringComparison.OrdinalIgnoreCase));

    // GET api/products/5
    [HttpGet("{id:int}")]
    public ActionResult<Product> GetById(int id)
    {
        var product = Products.FirstOrDefault(p => p.Id == id);
        return product is null ? NotFound() : product;
    }
}
