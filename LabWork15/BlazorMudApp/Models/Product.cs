namespace BlazorMudApp.Models;

/// <summary>Виріб ручної роботи в каталозі маркетплейсу.</summary>
public class Product
{
    public int Id { get; set; }
    public string Title { get; set; } = string.Empty;
    public string Category { get; set; } = string.Empty;
    public string Master { get; set; } = string.Empty;
    public string Description { get; set; } = string.Empty;
    public decimal PriceUah { get; set; }
    public double Rating { get; set; }
    public int Stock { get; set; }
    public bool IsCustomizable { get; set; }

    public bool InStock => Stock > 0;
}

/// <summary>Позиція в кошику покупця.</summary>
public class CartItem
{
    public required Product Product { get; init; }
    public int Quantity { get; set; } = 1;
    public decimal Total => Product.PriceUah * Quantity;
}
