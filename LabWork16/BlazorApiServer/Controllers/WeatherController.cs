using Microsoft.AspNetCore.Mvc;

namespace BlazorApiServer.Controllers
{
    [Route("api/[controller]")]
    [ApiController]
    public class WeatherController : ControllerBase
    {
        private static readonly string[] Summaries = new[]
        {
            "Sunny", "Cloudy", "Rainy", "Stormy", "Windy", "Snowy"
        };

        [HttpGet]
        public IEnumerable<string> Get()
        {
            return Summaries;
        }
    }
}
