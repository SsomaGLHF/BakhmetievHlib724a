using AutoMapper;
using OrdersManagement.API.DTOs;
using OrdersManagement.API.Models;

namespace OrdersManagement.API.Services;

public class OrderService : IOrderService
{
    private readonly InMemoryStore _store;
    private readonly IMapper _mapper;
    private readonly TimeProvider _clock;

    public OrderService(InMemoryStore store, IMapper mapper, TimeProvider clock)
    {
        _store = store;
        _mapper = mapper;
        _clock = clock;
    }

    public IReadOnlyList<OrderDto> GetAll()
    {
        lock (_store.SyncRoot)
            return _mapper.Map<List<OrderDto>>(_store.Orders);
    }

    public OrderDto GetById(int id)
    {
        lock (_store.SyncRoot)
            return _mapper.Map<OrderDto>(Find(id));
    }

    public OrderDto Create(CreateOrderDto dto)
    {
        lock (_store.SyncRoot)
        {
            var products = ResolveProducts(dto.CustomerId, dto.ProductIds);

            var order = _mapper.Map<Order>(dto);            // CreateOrderDto -> Order
            order.Id = _store.NextOrderId();
            var now = _clock.GetLocalNow().DateTime;
            // дата з точністю до секунди
            order.OrderDate = now.AddTicks(-(now.Ticks % TimeSpan.TicksPerSecond));
            order.Products = products;
            order.TotalAmount = products.Sum(p => p.Price);

            _store.Orders.Add(order);
            return _mapper.Map<OrderDto>(order);            // Order -> OrderDto
        }
    }

    public OrderDto Update(int id, UpdateOrderDto dto)
    {
        lock (_store.SyncRoot)
        {
            var order = Find(id);
            var products = ResolveProducts(dto.CustomerId, dto.ProductIds);

            _mapper.Map(dto, order);        // оновлює існуючий об'єкт
            order.Products = products;
            order.TotalAmount = products.Sum(p => p.Price);

            return _mapper.Map<OrderDto>(order);
        }
    }

    public void Delete(int id)
    {
        lock (_store.SyncRoot)
            _store.Orders.Remove(Find(id));
    }

    public IReadOnlyList<ProductDto> GetProducts()
    {
        lock (_store.SyncRoot)
            return _mapper.Map<List<ProductDto>>(_store.Products);
    }

    private Order Find(int id) =>
        _store.Orders.FirstOrDefault(o => o.Id == id)
        ?? throw new NotFoundException($"Замовлення з ідентифікатором {id} не знайдено.");

    /// <summary>Перевіряє дані та перетворює ідентифікатори продуктів на об'єкти Product.</summary>
    private List<Product> ResolveProducts(int customerId, List<int>? productIds)
    {
        if (customerId <= 0)
            throw new ValidationException("CustomerId має бути додатним числом.");
        if (productIds is null || productIds.Count == 0)
            throw new ValidationException("Замовлення має містити хоча б один продукт.");

        var missing = productIds.Where(id => _store.Products.All(p => p.Id != id)).Distinct().ToList();
        if (missing.Count > 0)
            throw new ValidationException($"Продукти з ідентифікаторами {string.Join(", ", missing)} не існують.");

        return productIds.Select(id => _store.Products.First(p => p.Id == id)).ToList();
    }
}
