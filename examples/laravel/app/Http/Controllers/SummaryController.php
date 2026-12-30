<?php

namespace App\Http\Controllers;

use App\Ai\Agents\Summarizer;
use Illuminate\Http\Client\RequestException;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Laravel\Ai\Exceptions\AiException;
use Laravel\Ai\Exceptions\ProviderOverloadedException;
use Laravel\Ai\Exceptions\RateLimitedException;
use Laravel\Ai\Responses\Data\FinishReason;

class SummaryController
{
    public function __invoke(Request $request, Summarizer $summarizer): JsonResponse
    {
        $request->validate(['text' => ['required', 'string', 'max:20000']]);

        try {
            $response = $summarizer->prompt($request->string('text')->value());
        } catch (RateLimitedException|ProviderOverloadedException $e) {
            report($e);

            return response()->json(['message' => 'The AI service is busy, try again later.'], 503);
        } catch (AiException|RequestException $e) {
            report($e);

            return response()->json(['message' => 'The AI service is unavailable.'], 502);
        }

        if ($response->steps->last()?->finishReason !== FinishReason::Stop || trim($response->text) === '') {
            return response()->json(['message' => 'The AI service returned an incomplete answer.'], 502);
        }

        return response()->json(['summary' => trim($response->text)]);
    }
}
