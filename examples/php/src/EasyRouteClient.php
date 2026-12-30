<?php

declare(strict_types=1);

namespace EasyRoute;

use GuzzleHttp\Client as HttpClient;
use OpenAI;
use OpenAI\Contracts\ClientContract;
use OpenAI\Exceptions\ErrorException;
use OpenAI\Exceptions\RateLimitException;
use OpenAI\Exceptions\ServerException;
use OpenAI\Exceptions\TransporterException;
use OpenAI\Responses\Chat\CreateResponse;
use Psr\Http\Client\ClientInterface;

/**
 * Asks AI models questions through the EasyRoute API with the openai-php client.
 */
final readonly class EasyRouteClient
{
    private const string BASE_URL = 'https://api.easyroute.space/v1';

    private const string MODEL = 'deepseek-v4.1-flash';

    private const int MAX_TOKENS = 512;

    /** EasyRoute stops waiting for the model after this time. */
    private const int SERVER_TIMEOUT_MS = 25_000;

    /**
     * Longer than the server timeout on purpose: a request abandoned by the client
     * is still completed by the model and charged in full.
     */
    private const int CLIENT_TIMEOUT_SECONDS = 30;

    public function __construct(private ClientContract $openai) {}

    public static function create(string $apiKey, ?ClientInterface $http = null): self
    {
        return new self(
            OpenAI::factory()
                ->withApiKey($apiKey)
                ->withBaseUri(self::BASE_URL)
                ->withHttpHeader('X-EasyRoute-Timeout', (string) self::SERVER_TIMEOUT_MS)
                ->withHttpClient($http ?? new HttpClient(['timeout' => self::CLIENT_TIMEOUT_SECONDS]))
                ->make(),
        );
    }

    /**
     * Sends one question. The client never retries on its own, so one call is at most one paid request.
     *
     * @throws EasyRouteException
     */
    public function ask(string $question): Answer
    {
        try {
            $response = $this->openai->chat()->create([
                'model' => self::MODEL,
                'max_tokens' => self::MAX_TOKENS,
                'messages' => [['role' => 'user', 'content' => $question]],
            ]);
        } catch (ErrorException|RateLimitException|ServerException $e) {
            throw EasyRouteException::fromResponse($e->response, $e);
        } catch (TransporterException $e) {
            throw new EasyRouteException("No response from EasyRoute: {$e->getMessage()}", previous: $e);
        }

        return new Answer(
            text: $this->completeText($response),
            model: $response->model,
            inputTokens: $response->usage->promptTokens ?? 0,
            outputTokens: $response->usage->completionTokens ?? 0,
            costUsd: $this->cost($response),
        );
    }

    /**
     * Returns the text of the answer unless it is empty or cut off.
     */
    private function completeText(CreateResponse $response): string
    {
        $choice = $response->choices[0] ?? throw new EasyRouteException('The model returned no answer.');

        if ($choice->finishReason !== 'stop') {
            throw new EasyRouteException("The answer is incomplete, finish reason: {$choice->finishReason}.");
        }

        $text = trim($choice->message->content ?? '');

        return $text !== '' ? $text : throw new EasyRouteException('The model returned an empty answer.');
    }

    /**
     * The SDK drops the non-standard "usage.cost" field, but the same amount comes in a header.
     */
    private function cost(CreateResponse $response): ?float
    {
        $cost = $response->meta()->custom->headers['x-easyroute-cost'] ?? null;

        return is_numeric($cost) ? (float) $cost : null;
    }
}
