namespace BlazorApiServer.Models;

public record Product(int Id, string Title, string Category, string Master,
    decimal PriceUah, int Stock, bool IsCustomizable);
