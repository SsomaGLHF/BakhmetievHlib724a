namespace OrdersManagement.API.DTOs;

/// <summary>DTO для читання замовлення: замість повного списку продуктів – лише їх ідентифікатори.</summary>
public class OrderDto
{
    public int Id { get; set; }
    public int CustomerId { get; set; }
    public DateTime OrderDate { get; set; }
    public decimal TotalAmount { get; set; }
    public List<int> ProductIds { get; set; } = new();
}

/// <summary>DTO для створення замовлення: Id, дату та суму формує сервер.</summary>
public class CreateOrderDto
{
    public int CustomerId { get; set; }
    public List<int> ProductIds { get; set; } = new();
}

/// <summary>DTO для оновлення замовлення.</summary>
public class UpdateOrderDto
{
    public int CustomerId { get; set; }
    public List<int> ProductIds { get; set; } = new();
}

/// <summary>DTO продукту для каталогу.</summary>
public class ProductDto
{
    public int Id { get; set; }
    public string Name { get; set; } = string.Empty;
    public decimal Price { get; set; }
}
