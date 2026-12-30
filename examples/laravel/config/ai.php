<?php

return [

    'default' => 'easyroute',

    'providers' => [

        'easyroute' => [
            'driver' => 'openai-compatible',
            'url' => env('EASYROUTE_URL', 'https://api.easyroute.space/v1'),
            'key' => env('EASYROUTE_API_KEY'),

            // EasyRoute stops waiting for the model after 25 seconds. Keep the timeout of every agent
            // longer: a request abandoned by the client is still completed and charged in full.
            'headers' => ['X-EasyRoute-Timeout' => '25000'],

            'models' => [
                'text' => ['default' => 'deepseek-v4.1-flash'],
            ],
        ],

    ],

];
