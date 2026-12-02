using OrdersManagement.API.Models;

namespace OrdersManagement.API.Services;

/// <summary>Сховище в пам'яті (замість БД) з тестовими даними.</summary>
public class InMemoryStore
{
    private int _nextOrderId = 3;
    public object SyncRoot { get; } = new();

    public List<Product> Products { get; } = new()
    {
        new Product { Id = 1, Name = "Глечик з петриківським розписом", Price = 850m },
        new Product { Id = 2, Name = "Набір чашок \"Ранок\" (2 шт.)", Price = 1200m },
        new Product { Id = 3, Name = "Обробна дошка з горіха", Price = 950m },
        new Product { Id = 4, Name = "Дерев'яний конструктор для дітей", Price = 1450m }
    };

    public List<Order> Orders { get; } = new();

    public InMemoryStore()
    {
        Orders.Add(new Order
        {
            Id = 1, CustomerId = 101, OrderDate = new DateTime(2026, 11, 20, 14, 30, 0),
            Products = new() { Products[0], Products[2] }, TotalAmount = 1800m
        });
        Orders.Add(new Order
        {
            Id = 2, CustomerId = 102, OrderDate = new DateTime(2026, 11, 25, 10, 15, 0),
            Products = new() { Products[1] }, TotalAmount = 1200m
        });
    }

    public int NextOrderId() => _nextOrderId++;
}
