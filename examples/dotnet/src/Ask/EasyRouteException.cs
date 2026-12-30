using System.ClientModel.Primitives;
using System.Text.Json;

namespace EasyRoute;

/// <summary>
/// The question was not answered: EasyRoute reported an error, did not respond, or the answer is unusable.
/// </summary>
public sealed class EasyRouteException(string message, Exception? innerException = null)
    : Exception(message, innerException)
{
    /// <summary>HTTP status, or null if there was no error response.</summary>
    public int? Status { get; private init; }

    /// <summary>Stable code: "insufficient_balance", "deadline_exceeded" and so on.</summary>
    public string? Code { get; private init; }

    /// <summary>Finds the request in the EasyRoute log.</summary>
    public string? RequestId { get; private init; }

    /// <summary>Charged for interrupted attempts, or null if unknown or nothing.</summary>
    public decimal? CostUsd { get; private init; }

    /// <summary>
    /// Whether it makes sense to repeat the request after a pause.
    /// "deadline_exceeded" is not on the list on purpose: every interrupted attempt is paid.
    /// </summary>
    public bool IsRetryable => Code is "rate_limited" or "too_many_concurrent" or "server_is_overloaded";

    internal static EasyRouteException FromResponse(PipelineResponse response, Exception cause)
    {
        var error = ReadError(response);
        var code = error?.Code ?? "unknown_error";
        var cost = error?.Usage?.Cost;
        response.Headers.TryGetValue("X-Request-Id", out var requestId);

        var message = $"EasyRoute error {response.Status} {code}: " +
                      $"{error?.Message ?? response.ReasonPhrase} (request {requestId})";
        if (cost is { } usd)
        {
            message += $", charged {Money.Format(usd)}";
        }

        return new EasyRouteException(message, cause)
        {
            Status = response.Status,
            Code = code,
            RequestId = requestId,
            CostUsd = cost,
        };
    }

    private static ErrorDetails? ReadError(PipelineResponse response)
    {
        try
        {
            return response.Content.ToObjectFromJson<ErrorBody>(JsonSerializerOptions.Web)?.Error;
        }
        catch (JsonException)
        {
            return null;
        }
    }

    private sealed record ErrorBody(ErrorDetails? Error);

    private sealed record ErrorDetails(string? Code, string? Message, ErrorUsage? Usage);

    private sealed record ErrorUsage(decimal? Cost);
}
