using Microsoft.AspNetCore.Mvc;
using OrdersManagement.API.Services;

namespace OrdersManagement.API.Middleware;

/// <summary>Перетворює винятки сервісу на відповіді у форматі ProblemDetails.</summary>
public class ExceptionHandlingMiddleware(RequestDelegate next)
{
    public async Task InvokeAsync(HttpContext context)
    {
        try
        {
            await next(context);
        }
        catch (Exception ex)
        {
            var (status, title) = ex switch
            {
                NotFoundException => (StatusCodes.Status404NotFound, "Не знайдено"),
                ValidationException => (StatusCodes.Status400BadRequest, "Некоректні дані"),
                _ => (StatusCodes.Status500InternalServerError, "Внутрішня помилка сервера")
            };

            context.Response.StatusCode = status;
            await context.Response.WriteAsJsonAsync(new ProblemDetails
            {
                Title = title,
                Status = status,
                Detail = status == 500 ? null : ex.Message,
                Instance = context.Request.Path
            }, options: null, contentType: "application/problem+json");
        }
    }
}
