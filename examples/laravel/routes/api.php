<?php

use App\Http\Controllers\SummaryController;
use Illuminate\Support\Facades\Route;

// Every call costs money: add authentication before publishing this route.
Route::post('/summaries', SummaryController::class)->middleware('throttle:10,1');
