namespace OrdersManagement.API.Models;

/// <summary>Замовлення (доменна модель): містить повні об'єкти продуктів.</summary>
public class Order
{
    public int Id { get; set; }
    public int CustomerId { get; set; }
    public DateTime OrderDate { get; set; }
    public decimal TotalAmount { get; set; }
    public List<Product> Products { get; set; } = new();
}
