using EasyRoute;

var question = string.Join(' ', args);
var apiKey = Environment.GetEnvironmentVariable("EASYROUTE_API_KEY");

if (question.Length == 0 || string.IsNullOrEmpty(apiKey))
{
    Console.Error.WriteLine("Usage: EASYROUTE_API_KEY=... dotnet run --project src/Ask -- \"your question\"");
    return 2;
}

try
{
    var answer = await new EasyRouteClient(apiKey).AskAsync(question);

    Console.WriteLine(answer.Text);
    Console.Error.WriteLine(
        $"{answer.Model}: {answer.InputTokens} input + {answer.OutputTokens} output tokens, " +
        (answer.CostUsd is { } cost ? Money.Format(cost) : "cost not reported"));
    return 0;
}
catch (EasyRouteException e)
{
    Console.Error.WriteLine(e.Message);
    return 1;
}
