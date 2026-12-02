namespace OrdersManagement.API.Models;

/// <summary>Виріб ручної роботи (доменна модель).</summary>
public class Product
{
    public int Id { get; set; }
    public string Name { get; set; } = string.Empty;
    public decimal Price { get; set; }          // ціна в гривнях
}
