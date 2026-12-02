using OrdersManagement.API.Mapping;
using OrdersManagement.API.Middleware;
using OrdersManagement.API.Services;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddControllers();
builder.Services.AddEndpointsApiExplorer();
builder.Services.AddSwaggerGen(c =>
{
    c.SwaggerDoc("v1", new() { Title = "Orders Management API", Version = "v1",
        Description = "ЛР13: керування замовленнями з використанням DTO та AutoMapper." });
    var xml = Path.Combine(AppContext.BaseDirectory, "OrdersManagement.API.xml");
    if (File.Exists(xml)) c.IncludeXmlComments(xml);
});

// AutoMapper: реєстрація профілю мапінгу
builder.Services.AddAutoMapper(cfg => { }, typeof(MappingProfile));

builder.Services.AddSingleton(TimeProvider.System);
builder.Services.AddSingleton<InMemoryStore>();
builder.Services.AddScoped<IOrderService, OrderService>();

var app = builder.Build();

app.UseMiddleware<ExceptionHandlingMiddleware>();

if (app.Environment.IsDevelopment())
{
    app.UseSwagger();
    app.UseSwaggerUI();
}

app.MapControllers();

app.Run();

public partial class Program;
