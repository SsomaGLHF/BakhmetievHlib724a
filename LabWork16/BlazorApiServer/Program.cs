var builder = WebApplication.CreateBuilder(args);

builder.Services.AddControllers();

// Дозвіл запитів від Blazor-клієнта, що працює на іншому порту
builder.Services.AddCors(options => options.AddPolicy("BlazorClient", policy =>
    policy.WithOrigins("https://localhost:7016")
          .AllowAnyHeader()
          .AllowAnyMethod()));

var app = builder.Build();

app.UseHttpsRedirection();
app.UseCors("BlazorClient");
app.MapControllers();

app.Run();
