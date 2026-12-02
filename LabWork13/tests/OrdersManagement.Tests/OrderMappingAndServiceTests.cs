using AutoMapper;
using Microsoft.Extensions.Logging.Abstractions;
using OrdersManagement.API.DTOs;
using OrdersManagement.API.Mapping;
using OrdersManagement.API.Models;
using OrdersManagement.API.Services;

namespace OrdersManagement.Tests;

/// <summary>Фіксований час для детермінованих тестів.</summary>
internal sealed class FixedTimeProvider(DateTimeOffset now) : TimeProvider
{
    public override DateTimeOffset GetUtcNow() => now;
    public override TimeZoneInfo LocalTimeZone => TimeZoneInfo.Utc;
}

public class OrderMappingTests
{
    private static readonly MapperConfiguration Config =
        new(cfg => cfg.AddProfile<MappingProfile>(), NullLoggerFactory.Instance);
    private readonly IMapper _mapper = Config.CreateMapper();

    [Fact]
    public void MappingProfile_ConfigurationIsValid() => Config.AssertConfigurationIsValid();

    [Fact]
    public void Order_To_OrderDto_ReplacesProductsWithIds()
    {
        var order = new Order
        {
            Id = 7, CustomerId = 101,
            OrderDate = new DateTime(2026, 12, 1), TotalAmount = 2050m,
            Products = new()
            {
                new Product { Id = 2, Price = 1200m },
                new Product { Id = 1, Price = 850m }
            }
        };

        var dto = _mapper.Map<OrderDto>(order);

        Assert.Equal(7, dto.Id);
        Assert.Equal(101, dto.CustomerId);
        Assert.Equal(order.OrderDate, dto.OrderDate);
        Assert.Equal(2050m, dto.TotalAmount);
        Assert.Equal(new[] { 2, 1 }, dto.ProductIds);
    }

    [Fact]
    public void CreateOrderDto_To_Order_CopiesOnlyCustomerId()
    {
        var order = _mapper.Map<Order>(new CreateOrderDto { CustomerId = 55, ProductIds = new() { 1 } });

        Assert.Equal(55, order.CustomerId);
        Assert.Equal(0, order.Id);
        Assert.Equal(0m, order.TotalAmount);
        Assert.Empty(order.Products);
    }

    [Fact]
    public void OrderList_To_OrderDtoList()
    {
        var orders = new List<Order> { new() { Id = 1 }, new() { Id = 2 } };
        var dtos = _mapper.Map<List<OrderDto>>(orders);
        Assert.Equal(new[] { 1, 2 }, dtos.Select(d => d.Id));
    }
}

public class OrderServiceTests
{
    private static readonly DateTimeOffset Now = new(2026, 12, 2, 12, 0, 0, TimeSpan.Zero);
    private readonly OrderService _service;

    public OrderServiceTests()
    {
        var mapper = new MapperConfiguration(cfg => cfg.AddProfile<MappingProfile>(), NullLoggerFactory.Instance)
            .CreateMapper();
        _service = new OrderService(new InMemoryStore(), mapper, new FixedTimeProvider(Now));
    }

    [Fact]
    public void GetAll_ReturnsSeededOrdersAsDto()
    {
        var orders = _service.GetAll();
        Assert.Equal(2, orders.Count);
        Assert.Equal(new[] { 1, 3 }, orders[0].ProductIds);
    }

    [Fact]
    public void Create_ComputesTotalAndDate()
    {
        var dto = _service.Create(new CreateOrderDto { CustomerId = 103, ProductIds = new() { 2, 4 } });

        Assert.Equal(3, dto.Id);
        Assert.Equal(2650m, dto.TotalAmount);           // 1200 + 1450
        Assert.Equal(Now.DateTime, dto.OrderDate);
        Assert.Equal(new[] { 2, 4 }, dto.ProductIds);
        Assert.Equal(3, _service.GetAll().Count);
    }

    [Fact]
    public void Create_SameProductTwice_CountsTwice()
    {
        var dto = _service.Create(new CreateOrderDto { CustomerId = 103, ProductIds = new() { 1, 1 } });
        Assert.Equal(1700m, dto.TotalAmount);
    }

    [Theory]
    [InlineData(0, new[] { 1 })]          // некоректний CustomerId
    [InlineData(101, new int[0])]        // порожній список продуктів
    [InlineData(101, new[] { 1, 99 })]   // неіснуючий продукт
    public void Create_InvalidData_Throws(int customerId, int[] productIds)
    {
        Assert.Throws<ValidationException>(() =>
            _service.Create(new CreateOrderDto { CustomerId = customerId, ProductIds = productIds.ToList() }));
        Assert.Equal(2, _service.GetAll().Count);
    }

    [Fact]
    public void Update_ChangesProductsAndRecalculatesTotal()
    {
        var dto = _service.Update(2, new UpdateOrderDto { CustomerId = 202, ProductIds = new() { 3 } });

        Assert.Equal(2, dto.Id);
        Assert.Equal(202, dto.CustomerId);
        Assert.Equal(950m, dto.TotalAmount);
        Assert.Equal(new DateTime(2026, 11, 25, 10, 15, 0), dto.OrderDate);  // дата не змінюється
    }

    [Fact]
    public void Update_UnknownOrder_ThrowsNotFound() =>
        Assert.Throws<NotFoundException>(() =>
            _service.Update(42, new UpdateOrderDto { CustomerId = 1, ProductIds = new() { 1 } }));

    [Fact]
    public void Delete_RemovesOrder()
    {
        _service.Delete(1);
        Assert.Throws<NotFoundException>(() => _service.GetById(1));
        Assert.Single(_service.GetAll());
    }

    [Fact]
    public void Delete_UnknownOrder_ThrowsNotFound() =>
        Assert.Throws<NotFoundException>(() => _service.Delete(42));
}
