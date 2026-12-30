using System.Net;
using System.Text.Json.Nodes;

namespace EasyRoute.Tests;

public sealed class EasyRouteClientTests
{
    private static CancellationToken Cancellation => TestContext.Current.CancellationToken;

    [Fact]
    public async Task SendsTheDocumentedRequest()
    {
        var api = new FakeApi(HttpStatusCode.OK, AnswerBody());

        await api.CreateClient().AskAsync("What is a gateway?", Cancellation);

        var (request, body) = Assert.Single(api.Requests);
        Assert.Equal(HttpMethod.Post, request.Method);
        Assert.Equal("https://api.easyroute.space/v1/chat/completions", request.RequestUri?.ToString());
        Assert.Equal("Bearer test-key", request.Headers.Authorization?.ToString());
        Assert.Equal("25000", Assert.Single(request.Headers.GetValues("X-EasyRoute-Timeout")));

        var json = JsonNode.Parse(body)!;
        Assert.Equal("deepseek-v4.1-flash", (string?)json["model"]);
        Assert.Equal(512, (int?)json["max_completion_tokens"]);
        var message = Assert.Single(json["messages"]!.AsArray())!;
        Assert.Equal("user", (string?)message["role"]);
        Assert.Equal("What is a gateway?", (string?)message["content"]);
    }

    [Fact]
    public async Task ReturnsTheAnswerWithTokensAndCost()
    {
        var api = new FakeApi(HttpStatusCode.OK, AnswerBody(), cost: "0.000111");

        var answer = await api.CreateClient().AskAsync("Hi", Cancellation);

        Assert.Equal(new Answer("It routes API calls.", "deepseek-v4.1-flash", 12, 5, 0.000111m), answer);
    }

    [Fact]
    public async Task MissingCostIsUnknownRatherThanZero()
    {
        var api = new FakeApi(HttpStatusCode.OK, AnswerBody());

        Assert.Null((await api.CreateClient().AskAsync("Hi", Cancellation)).CostUsd);
    }

    [Theory]
    [InlineData("It routes", "length", "The answer is incomplete, finish reason: Length.")]
    [InlineData(" ", "stop", "The model returned an empty answer.")]
    public async Task RejectsAnUnusableAnswer(string text, string finishReason, string message)
    {
        var api = new FakeApi(HttpStatusCode.OK, AnswerBody(text, finishReason));

        var error = await AskAndFail(api);

        Assert.Equal(message, error.Message);
    }

    [Theory]
    [InlineData(401, "invalid_api_key", false)]
    [InlineData(402, "insufficient_balance", false)]
    [InlineData(429, "rate_limited", true)]
    [InlineData(429, "key_limit_reached", false)]
    [InlineData(503, "server_is_overloaded", true)]
    [InlineData(504, "deadline_exceeded", false)]
    public async Task NeverRepeatsAFailedRequest(int status, string code, bool retryable)
    {
        var api = new FakeApi(
            (HttpStatusCode)status,
            $$"""{ "error": { "message": "Explanation", "type": "{{code}}", "code": "{{code}}" } }""");

        var error = await AskAndFail(api);

        Assert.Single(api.Requests);
        Assert.Equal(status, error.Status);
        Assert.Equal(code, error.Code);
        Assert.Equal("req_test", error.RequestId);
        Assert.Equal(retryable, error.IsRetryable);
        Assert.Equal($"EasyRoute error {status} {code}: Explanation (request req_test)", error.Message);
    }

    [Fact]
    public async Task ReportsTheCostOfAnInterruptedAttempt()
    {
        var api = new FakeApi(
            HttpStatusCode.GatewayTimeout,
            """{ "error": { "message": "Too slow", "code": "deadline_exceeded", "usage": { "cost": 0.0004 } } }""");

        var error = await AskAndFail(api);

        Assert.Equal(0.0004m, error.CostUsd);
        Assert.EndsWith("charged $0.000400", error.Message);
    }

    [Fact]
    public async Task SurvivesAnErrorThatIsNotJson()
    {
        var api = new FakeApi(HttpStatusCode.BadGateway, "<h1>Bad Gateway</h1>");

        var error = await AskAndFail(api);

        Assert.Equal("EasyRoute error 502 unknown_error: Bad Gateway (request req_test)", error.Message);
    }

    [Fact]
    public async Task DoesNotRepeatTheRequestAfterAClientTimeout()
    {
        var api = new FakeApi(HttpStatusCode.OK, "") { Failure = new TaskCanceledException("Timed out") };

        var error = await AskAndFail(api);

        Assert.Single(api.Requests);
        Assert.StartsWith("No response from EasyRoute:", error.Message);
    }

    private static Task<EasyRouteException> AskAndFail(FakeApi api) =>
        Assert.ThrowsAsync<EasyRouteException>(() => api.CreateClient().AskAsync("Hi", Cancellation));

    private static string AnswerBody(string text = "It routes API calls.", string finishReason = "stop") => $$"""
        {
          "id": "chatcmpl-1",
          "object": "chat.completion",
          "created": 1798600000,
          "model": "deepseek-v4.1-flash",
          "choices": [
            {
              "index": 0,
              "finish_reason": "{{finishReason}}",
              "message": { "role": "assistant", "content": "{{text}}" }
            }
          ],
          "usage": { "prompt_tokens": 12, "completion_tokens": 5, "total_tokens": 17 }
        }
        """;
}
