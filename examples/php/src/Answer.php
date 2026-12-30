<?php

declare(strict_types=1);

namespace EasyRoute;

/**
 * A complete reply of the model.
 */
final readonly class Answer
{
    /**
     * @param  ?float  $costUsd  null if the API did not report it, which does not mean "free"
     */
    public function __construct(
        public string $text,
        public string $model,
        public int $inputTokens,
        public int $outputTokens,
        public ?float $costUsd,
    ) {}
}
