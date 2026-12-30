using System.ClientModel;
using System.ClientModel.Primitives;
using OpenAI;
using OpenAI.Chat;

namespace EasyRoute;

/// <summary>Asks AI models questions through the EasyRoute API with the official OpenAI .NET SDK.</summary>
public sealed class EasyRouteClient
{
    private const string Model = "deepseek-v4.1-flash";
    private const int MaxTokens = 512;

    private static readonly Uri BaseUrl = new("https://api.easyroute.space/v1");

    /// <summary>EasyRoute stops waiting for the model after this time.</summary>
    private static readonly TimeSpan ServerTimeout = TimeSpan.FromSeconds(25);

    /// <summary>
    /// Longer than the server timeout on purpose: a request abandoned by the client
    /// is still completed by the model and charged in full.
    /// </summary>
    private static readonly TimeSpan ClientTimeout = TimeSpan.FromSeconds(30);

    private readonly ChatClient _chat;

    /// <param name="apiKey">EasyRoute API key.</param>
    /// <param name="transport">Replaces the HTTP transport, for example in tests.</param>
    public EasyRouteClient(string apiKey, PipelineTransport? transport = null)
    {
        var options = new OpenAIClientOptions
        {
            Endpoint = BaseUrl,
            NetworkTimeout = ClientTimeout,
            // By default the SDK repeats a 504 up to three times, and every interrupted attempt is paid.
            RetryPolicy = new ClientRetryPolicy(maxRetries: 0),
            Transport = transport,
        };
        options.AddPolicy(new TimeoutHeaderPolicy(ServerTimeout), PipelinePosition.PerCall);

        _chat = new ChatClient(Model, new ApiKeyCredential(apiKey), options);
    }

    /// <summary>
    /// Sends one question. The client never retries on its own, so one call is at most one paid request.
    /// </summary>
    /// <exception cref="EasyRouteException">The question was not answered.</exception>
    public async Task<Answer> AskAsync(string question, CancellationToken cancellationToken = default)
    {
        ClientResult<ChatCompletion> result;
        try
        {
            result = await _chat.CompleteChatAsync(
                [new UserChatMessage(question)],
                new ChatCompletionOptions { MaxOutputTokenCount = MaxTokens },
                cancellationToken);
        }
        catch (ClientResultException e) when (e.GetRawResponse() is { } response)
        {
            throw EasyRouteException.FromResponse(response, e);
        }
        catch (Exception e) when (e is ClientResultException or HttpRequestException ||
                                  (e is OperationCanceledException && !cancellationToken.IsCancellationRequested))
        {
            throw new EasyRouteException($"No response from EasyRoute: {e.Message}", e);
        }

        var completion = result.Value;

        // The typed usage has no "cost", but EasyRoute sends the same amount in a header.
        result.GetRawResponse().Headers.TryGetValue("X-EasyRoute-Cost", out var cost);

        return new Answer(
            CompleteText(completion),
            completion.Model,
            completion.Usage.InputTokenCount,
            completion.Usage.OutputTokenCount,
            Money.Parse(cost));
    }

    /// <summary>Returns the text of the answer unless it is empty or cut off.</summary>
    private static string CompleteText(ChatCompletion completion)
    {
        if (completion.FinishReason != ChatFinishReason.Stop)
        {
            throw new EasyRouteException($"The answer is incomplete, finish reason: {completion.FinishReason}.");
        }

        var text = string.Concat(completion.Content.Select(part => part.Text)).Trim();

        return text.Length > 0 ? text : throw new EasyRouteException("The model returned an empty answer.");
    }

    private sealed class TimeoutHeaderPolicy(TimeSpan timeout) : PipelinePolicy
    {
        public override void Process(PipelineMessage message, IReadOnlyList<PipelinePolicy> pipeline, int currentIndex)
        {
            AddHeader(message);
            ProcessNext(message, pipeline, currentIndex);
        }

        public override ValueTask ProcessAsync(
            PipelineMessage message, IReadOnlyList<PipelinePolicy> pipeline, int currentIndex)
        {
            AddHeader(message);
            return ProcessNextAsync(message, pipeline, currentIndex);
        }

        private void AddHeader(PipelineMessage message) =>
            message.Request.Headers.Set("X-EasyRoute-Timeout", $"{timeout.TotalMilliseconds:0}");
    }
}
