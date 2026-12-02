using Microsoft.AspNetCore.Mvc;
using OrdersManagement.API.DTOs;
using OrdersManagement.API.Services;

namespace OrdersManagement.API.Controllers;

[ApiController]
[Route("api/orders")]
public class OrdersController : ControllerBase
{
    private readonly IOrderService _orders;

    public OrdersController(IOrderService orders) => _orders = orders;

    /// <summary>Отримання списку всіх замовлень.</summary>
    [HttpGet]
    public ActionResult<IReadOnlyList<OrderDto>> GetAll() => Ok(_orders.GetAll());

    /// <summary>Отримання замовлення за ідентифікатором.</summary>
    [HttpGet("{id:int}")]
    public ActionResult<OrderDto> GetById(int id) => Ok(_orders.GetById(id));

    /// <summary>Створення нового замовлення.</summary>
    [HttpPost]
    public ActionResult<OrderDto> Create(CreateOrderDto dto)
    {
        var created = _orders.Create(dto);
        return CreatedAtAction(nameof(GetById), new { id = created.Id }, created);
    }

    /// <summary>Оновлення даних замовлення.</summary>
    [HttpPut("{id:int}")]
    public ActionResult<OrderDto> Update(int id, UpdateOrderDto dto) =>
        Ok(_orders.Update(id, dto));

    /// <summary>Видалення замовлення.</summary>
    [HttpDelete("{id:int}")]
    public IActionResult Delete(int id)
    {
        _orders.Delete(id);
        return NoContent();
    }
}
