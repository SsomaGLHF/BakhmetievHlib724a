namespace QuizApp.Models;

public class Quiztask
{
    public int Id { get; set; }
    public string QuizQuestion { get; set; }
    public string QuizAnswer { get; set; }

    // Автор запитання (логін користувача, який його створив)
    public string? Owner { get; set; }

    public Quiztask()
    {
    }
}
