<?php

declare(strict_types=1);

namespace EasyRoute;

use Psr\Http\Message\ResponseInterface;
use RuntimeException;
use Throwable;

/**
 * The question was not answered: EasyRoute reported an error, did not respond, or the answer is unusable.
 */
final class EasyRouteException extends RuntimeException
{
    /**
     * @param  ?int  $status  HTTP status, null if there was no error response
     * @param  ?string  $errorCode  stable code: "insufficient_balance", "deadline_exceeded" and so on
     * @param  ?string  $requestId  finds the request in the EasyRoute log
     * @param  ?float  $costUsd  charged for interrupted attempts, null if unknown or nothing
     */
    public function __construct(
        string $message,
        public readonly ?int $status = null,
        public readonly ?string $errorCode = null,
        public readonly ?string $requestId = null,
        public readonly ?float $costUsd = null,
        ?Throwable $previous = null,
    ) {
        parent::__construct($message, previous: $previous);
    }

    public static function fromResponse(ResponseInterface $response, Throwable $previous): self
    {
        /** @var array{error?: array{message?: string, code?: string, usage?: array{cost?: float}}}|null $body */
        $body = json_decode((string) $response->getBody(), associative: true);

        $status = $response->getStatusCode();
        $code = $body['error']['code'] ?? 'unknown_error';
        $requestId = $response->getHeaderLine('X-Request-Id');
        $cost = $body['error']['usage']['cost'] ?? null;

        $message = sprintf(
            'EasyRoute error %d %s: %s (request %s)',
            $status,
            $code,
            $body['error']['message'] ?? $response->getReasonPhrase(),
            $requestId,
        );

        if ($cost !== null) {
            $message .= sprintf(', charged $%.6f', $cost);
        }

        return new self($message, $status, $code, $requestId, $cost, $previous);
    }

    /**
     * Whether it makes sense to repeat the request after a pause.
     *
     * "deadline_exceeded" is not on the list on purpose: every interrupted attempt is paid.
     */
    public function isRetryable(): bool
    {
        return in_array($this->errorCode, ['rate_limited', 'too_many_concurrent', 'server_is_overloaded'], true);
    }
}
