using System.ClientModel.Primitives;
using System.Net;
using System.Text;

namespace EasyRoute.Tests;

/// <summary>Stands in for EasyRoute and remembers the requests it has received.</summary>
internal sealed class FakeApi(HttpStatusCode status, string body, string? cost = null) : HttpMessageHandler
{
    public List<(HttpRequestMessage Message, string Body)> Requests { get; } = [];

    public Exception? Failure { get; init; }

    public EasyRouteClient CreateClient() => new("test-key", new HttpClientPipelineTransport(new HttpClient(this)));

    protected override async Task<HttpResponseMessage> SendAsync(
        HttpRequestMessage request, CancellationToken cancellationToken)
    {
        Requests.Add((request, await request.Content!.ReadAsStringAsync(cancellationToken)));

        if (Failure is not null)
        {
            throw Failure;
        }

        var response = new HttpResponseMessage(status)
        {
            Content = new StringContent(body, Encoding.UTF8, "application/json"),
        };
        response.Headers.Add("X-Request-Id", "req_test");
        if (cost is not null)
        {
            response.Headers.Add("X-EasyRoute-Cost", cost);
        }

        return response;
    }
}
