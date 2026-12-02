using Microsoft.AspNetCore.Mvc;
using OrdersManagement.API.DTOs;
using OrdersManagement.API.Services;

namespace OrdersManagement.API.Controllers;

[ApiController]
[Route("api/products")]
public class ProductsController : ControllerBase
{
    private readonly IOrderService _orders;

    public ProductsController(IOrderService orders) => _orders = orders;

    /// <summary>Каталог продуктів (довідник ідентифікаторів для замовлень).</summary>
    [HttpGet]
    public ActionResult<IReadOnlyList<ProductDto>> GetAll() => Ok(_orders.GetProducts());
}
