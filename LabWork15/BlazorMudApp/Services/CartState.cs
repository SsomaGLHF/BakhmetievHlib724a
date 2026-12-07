using BlazorMudApp.Models;

namespace BlazorMudApp.Services;

/// <summary>
/// Спільний стан кошика. Один екземпляр (Scoped у WebAssembly = на весь сеанс)
/// використовують різні компоненти; подія OnChange повідомляє їх про зміни.
/// </summary>
public class CartState
{
    private readonly List<CartItem> _items = [];

    public IReadOnlyList<CartItem> Items => _items;
    public int Count => _items.Sum(i => i.Quantity);
    public decimal Total => _items.Sum(i => i.Total);

    public event Action? OnChange;

    public void Add(Product product)
    {
        var item = _items.FirstOrDefault(i => i.Product.Id == product.Id);
        if (item is null)
            _items.Add(new CartItem { Product = product });
        else
            item.Quantity++;
        NotifyStateChanged();
    }

    public void ChangeQuantity(int productId, int delta)
    {
        var item = _items.FirstOrDefault(i => i.Product.Id == productId);
        if (item is null) return;

        item.Quantity += delta;
        if (item.Quantity <= 0)
            _items.Remove(item);
        NotifyStateChanged();
    }

    public void Remove(int productId)
    {
        _items.RemoveAll(i => i.Product.Id == productId);
        NotifyStateChanged();
    }

    public void Clear()
    {
        _items.Clear();
        NotifyStateChanged();
    }

    private void NotifyStateChanged() => OnChange?.Invoke();
}
