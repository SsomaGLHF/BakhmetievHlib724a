using OrdersManagement.API.DTOs;

namespace OrdersManagement.API.Services;

public interface IOrderService
{
    IReadOnlyList<OrderDto> GetAll();
    OrderDto GetById(int id);
    OrderDto Create(CreateOrderDto dto);
    OrderDto Update(int id, UpdateOrderDto dto);
    void Delete(int id);
    IReadOnlyList<ProductDto> GetProducts();
}
