<?php

declare(strict_types=1);

namespace EasyRoute\Tests;

use EasyRoute\EasyRouteClient;
use EasyRoute\EasyRouteException;
use GuzzleHttp\Client as HttpClient;
use GuzzleHttp\Exception\ConnectException;
use GuzzleHttp\Handler\MockHandler;
use GuzzleHttp\HandlerStack;
use GuzzleHttp\Middleware;
use GuzzleHttp\Psr7\Request;
use GuzzleHttp\Psr7\Response;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;
use Psr\Http\Message\RequestInterface;

final class EasyRouteClientTest extends TestCase
{
    /** @var list<RequestInterface> */
    private array $requests = [];

    public function test_it_sends_the_documented_request(): void
    {
        $this->client($this->answer())->ask('What is a gateway?');

        self::assertCount(1, $this->requests);
        $request = $this->requests[0];

        self::assertSame('POST', $request->getMethod());
        self::assertSame('https://api.easyroute.space/v1/chat/completions', (string) $request->getUri());
        self::assertSame('Bearer test-key', $request->getHeaderLine('Authorization'));
        self::assertSame('25000', $request->getHeaderLine('X-EasyRoute-Timeout'));
        self::assertSame([
            'model' => 'deepseek-v4.1-flash',
            'max_tokens' => 512,
            'messages' => [['role' => 'user', 'content' => 'What is a gateway?']],
        ], json_decode((string) $request->getBody(), associative: true));
    }

    public function test_it_returns_the_answer_with_tokens_and_cost(): void
    {
        $answer = $this->client($this->answer(headers: ['X-EasyRoute-Cost' => '0.000111']))->ask('Hi');

        self::assertSame('It routes API calls.', $answer->text);
        self::assertSame('deepseek-v4.1-flash', $answer->model);
        self::assertSame(12, $answer->inputTokens);
        self::assertSame(5, $answer->outputTokens);
        self::assertSame(0.000111, $answer->costUsd);
    }

    public function test_a_missing_cost_is_unknown_rather_than_zero(): void
    {
        self::assertNull($this->client($this->answer())->ask('Hi')->costUsd);
    }

    #[DataProvider('unusableAnswers')]
    public function test_it_rejects_an_unusable_answer(string $text, string $finishReason, string $message): void
    {
        $this->expectException(EasyRouteException::class);
        $this->expectExceptionMessage($message);

        $this->client($this->answer($text, $finishReason))->ask('Hi');
    }

    /** @return iterable<string, array{string, string, string}> */
    public static function unusableAnswers(): iterable
    {
        yield 'cut off' => ['It routes', 'length', 'The answer is incomplete, finish reason: length.'];
        yield 'empty' => [' ', 'stop', 'The model returned an empty answer.'];
    }

    #[DataProvider('errors')]
    public function test_it_never_repeats_a_failed_request(int $status, string $code, bool $retryable): void
    {
        try {
            $this->client($this->error($status, ['code' => $code]))->ask('Hi');
            self::fail('An exception was expected.');
        } catch (EasyRouteException $e) {
            self::assertSame($status, $e->status);
            self::assertSame($code, $e->errorCode);
            self::assertSame('req_test', $e->requestId);
            self::assertSame($retryable, $e->isRetryable());
            self::assertSame("EasyRoute error {$status} {$code}: Explanation (request req_test)", $e->getMessage());
        }

        self::assertCount(1, $this->requests);
    }

    /** @return iterable<string, array{int, string, bool}> */
    public static function errors(): iterable
    {
        yield 'wrong key' => [401, 'invalid_api_key', false];
        yield 'no money' => [402, 'insufficient_balance', false];
        yield 'too fast' => [429, 'rate_limited', true];
        yield 'key limit' => [429, 'key_limit_reached', false];
        yield 'overloaded' => [503, 'server_is_overloaded', true];
        yield 'too slow' => [504, 'deadline_exceeded', false];
    }

    public function test_it_survives_an_error_that_is_not_json(): void
    {
        $this->expectException(EasyRouteException::class);
        $this->expectExceptionMessage('EasyRoute error 502 unknown_error: Bad Gateway');

        $this->client(new Response(502, ['Content-Type' => 'text/html'], '<h1>Bad Gateway</h1>'))->ask('Hi');
    }

    public function test_it_reports_the_cost_of_an_interrupted_attempt(): void
    {
        $response = $this->error(504, ['code' => 'deadline_exceeded', 'usage' => ['cost' => 0.0004]]);

        $this->expectException(EasyRouteException::class);
        $this->expectExceptionMessage('charged $0.000400');

        $this->client($response)->ask('Hi');
    }

    public function test_it_does_not_repeat_the_request_after_a_client_timeout(): void
    {
        $timeout = new ConnectException('Operation timed out', new Request('POST', '/'));

        try {
            $this->client($timeout)->ask('Hi');
            self::fail('An exception was expected.');
        } catch (EasyRouteException $e) {
            self::assertSame('No response from EasyRoute: Operation timed out', $e->getMessage());
        }

        self::assertCount(1, $this->requests);
    }

    private function client(Response|ConnectException $result): EasyRouteClient
    {
        $handler = HandlerStack::create(new MockHandler([$result]));
        $handler->push(Middleware::tap(function (RequestInterface $request): void {
            $this->requests[] = $request;
        }));

        return EasyRouteClient::create('test-key', new HttpClient(['handler' => $handler]));
    }

    /** @param  array<string, string>  $headers */
    private function answer(
        string $text = 'It routes API calls.',
        string $finishReason = 'stop',
        array $headers = [],
    ): Response {
        return $this->json(200, [
            'id' => 'chatcmpl-1',
            'object' => 'chat.completion',
            'created' => 1798600000,
            'model' => 'deepseek-v4.1-flash',
            'choices' => [[
                'index' => 0,
                'finish_reason' => $finishReason,
                'message' => ['role' => 'assistant', 'content' => $text],
            ]],
            'usage' => ['prompt_tokens' => 12, 'completion_tokens' => 5, 'total_tokens' => 17],
        ], $headers);
    }

    /** @param  array<string, mixed>  $error */
    private function error(int $status, array $error): Response
    {
        return $this->json($status, ['error' => ['message' => 'Explanation', 'type' => 'error', ...$error]]);
    }

    /**
     * @param  array<string, mixed>  $body
     * @param  array<string, string>  $headers
     */
    private function json(int $status, array $body, array $headers = []): Response
    {
        return new Response(
            $status,
            ['Content-Type' => 'application/json', 'X-Request-Id' => 'req_test', ...$headers],
            json_encode($body, JSON_THROW_ON_ERROR),
        );
    }
}
