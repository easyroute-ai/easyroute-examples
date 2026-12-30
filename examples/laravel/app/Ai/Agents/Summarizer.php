<?php

namespace App\Ai\Agents;

use Laravel\Ai\Attributes\MaxTokens;
use Laravel\Ai\Attributes\Timeout;
use Laravel\Ai\Contracts\Agent;
use Laravel\Ai\Promptable;

#[MaxTokens(512)]
#[Timeout(30)]
class Summarizer implements Agent
{
    use Promptable;

    public function instructions(): string
    {
        return 'Summarize the text in two short sentences. Use the language of the text.';
    }
}
