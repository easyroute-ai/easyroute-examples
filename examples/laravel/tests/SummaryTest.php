<?php

namespace Tests;

use Illuminate\Http\Client\ConnectionException;
use Illuminate\Http\Client\Request;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Log;
use Illuminate\Support\Sleep;
use PHPUnit\Framework\Attributes\DataProvider;

final class SummaryTest extends TestCase
{
    protected function setUp(): void
    {
        parent::setUp();

        Http::preventStrayRequests();
        Sleep::fake();
    }

    public function test_it_sends_the_documented_request_and_returns_the_summary(): void
    {
        Http::fake(['api.easyroute.space/*' => Http::response($this->answer('A short summary.'))]);

        $this->postJson('/api/summaries', ['text' => 'A long text.'])
            ->assertOk()
            ->assertExactJson(['summary' => 'A short summary.']);

        Http::assertSentCount(1);
        Http::assertSent(fn (Request $request): bool => $request->method() === 'POST'
            && $request->url() === 'https://api.easyroute.space/v1/chat/completions'
            && $request->hasHeader('Authorization', 'Bearer test-key')
            && $request->hasHeader('X-EasyRoute-Timeout', '25000')
            && $request['model'] === 'deepseek-v4.1-flash'
            && $request['max_tokens'] === 512
            && data_get($request->data(), 'messages.0.role') === 'system'
            && data_get($request->data(), 'messages.1') === ['role' => 'user', 'content' => 'A long text.']);
    }

    public function test_it_rejects_an_empty_text_without_calling_the_api(): void
    {
        Http::fake();

        $this->postJson('/api/summaries', ['text' => ''])->assertUnprocessable();

        Http::assertNothingSent();
    }

    public function test_it_logs_the_cost_of_the_request(): void
    {
        Log::spy();
        Http::fake(['*' => Http::response($this->answer('Done.', cost: 0.000111), headers: ['X-Request-Id' => 'req_test'])]);

        $this->postJson('/api/summaries', ['text' => 'Text'])->assertOk();

        $this->assertLogged(['request_id' => 'req_test', 'status' => 200, 'error' => null, 'cost_usd' => 0.000111]);
    }

    public function test_it_does_not_repeat_a_timed_out_request_and_logs_its_cost(): void
    {
        Log::spy();
        Http::fake(['*' => Http::response(['error' => [
            'message' => 'Too slow',
            'code' => 'deadline_exceeded',
            'usage' => ['cost' => 0.0004],
        ]], 504, ['X-Request-Id' => 'req_test'])]);

        $this->postJson('/api/summaries', ['text' => 'Text'])->assertServiceUnavailable();

        Http::assertSentCount(1);
        $this->assertLogged([
            'request_id' => 'req_test', 'status' => 504, 'error' => 'deadline_exceeded', 'cost_usd' => 0.0004,
        ]);
    }

    #[DataProvider('errors')]
    public function test_it_hides_api_errors_from_the_visitor(int $status, string $code, int $expected): void
    {
        Http::fake(['*' => Http::response(['error' => ['message' => 'Explanation', 'code' => $code]], $status)]);

        $this->postJson('/api/summaries', ['text' => 'Text'])
            ->assertStatus($expected)
            ->assertDontSee('Explanation');

        Http::assertSentCount(1);
    }

    /** @return iterable<string, array{int, string, int}> */
    public static function errors(): iterable
    {
        yield 'wrong key' => [401, 'invalid_api_key', 502];
        yield 'no money' => [402, 'insufficient_balance', 502];
        yield 'too fast' => [429, 'rate_limited', 503];
        yield 'overloaded' => [503, 'server_is_overloaded', 503];
    }

    public function test_laravel_repeats_a_refused_request_once_if_asked_to_wait_briefly(): void
    {
        Http::fakeSequence()
            ->push(['error' => ['message' => 'Slow down', 'code' => 'rate_limited']], 429, ['Retry-After' => '2'])
            ->push($this->answer('Done.'));

        $this->postJson('/api/summaries', ['text' => 'Text'])->assertOk();

        Http::assertSentCount(2);
        Sleep::assertSleptTimes(1);
    }

    public function test_it_does_not_repeat_the_request_after_a_client_timeout(): void
    {
        $attempts = 0;
        Http::fake(function () use (&$attempts): never {
            $attempts++;

            throw new ConnectionException('Operation timed out');
        });

        $this->postJson('/api/summaries', ['text' => 'Text'])->assertStatus(502);

        self::assertSame(1, $attempts);
    }

    #[DataProvider('unusableAnswers')]
    public function test_it_rejects_an_unusable_answer(string $text, string $finishReason): void
    {
        Http::fake(['*' => Http::response($this->answer($text, $finishReason))]);

        $this->postJson('/api/summaries', ['text' => 'Text'])->assertStatus(502);
    }

    /** @return iterable<string, array{string, string}> */
    public static function unusableAnswers(): iterable
    {
        yield 'cut off' => ['A short', 'length'];
        yield 'empty' => [' ', 'stop'];
    }

    /** @return array<string, mixed> */
    private function answer(string $text, string $finishReason = 'stop', ?float $cost = null): array
    {
        return [
            'id' => 'chatcmpl-1',
            'object' => 'chat.completion',
            'created' => 1798600000,
            'model' => 'deepseek-v4.1-flash',
            'choices' => [[
                'index' => 0,
                'finish_reason' => $finishReason,
                'message' => ['role' => 'assistant', 'content' => $text],
            ]],
            'usage' => ['prompt_tokens' => 12, 'completion_tokens' => 5, 'total_tokens' => 17, 'cost' => $cost],
        ];
    }

    /** @param  array<string, mixed>  $context */
    private function assertLogged(array $context): void
    {
        Log::shouldHaveReceived('info', ['EasyRoute request', $context]);
    }
}
