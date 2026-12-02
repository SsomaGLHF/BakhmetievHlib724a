using AutoMapper;
using OrdersManagement.API.DTOs;
using OrdersManagement.API.Models;

namespace OrdersManagement.API.Mapping;

public class MappingProfile : Profile
{
    public MappingProfile()
    {
        CreateMap<Product, ProductDto>();

        // Order -> OrderDto: список продуктів згортається до списку їх Id
        CreateMap<Order, OrderDto>()
            .ForMember(dest => dest.ProductIds,
                       opt => opt.MapFrom(src => src.Products.Select(p => p.Id)));

        // CreateOrderDto / UpdateOrderDto -> Order: копіюється лише CustomerId,
        // службові поля та продукти заповнює сервіс
        CreateMap<CreateOrderDto, Order>()
            .ForMember(dest => dest.Id, opt => opt.Ignore())
            .ForMember(dest => dest.OrderDate, opt => opt.Ignore())
            .ForMember(dest => dest.TotalAmount, opt => opt.Ignore())
            .ForMember(dest => dest.Products, opt => opt.Ignore());

        CreateMap<UpdateOrderDto, Order>()
            .ForMember(dest => dest.Id, opt => opt.Ignore())
            .ForMember(dest => dest.OrderDate, opt => opt.Ignore())
            .ForMember(dest => dest.TotalAmount, opt => opt.Ignore())
            .ForMember(dest => dest.Products, opt => opt.Ignore());
    }
}
