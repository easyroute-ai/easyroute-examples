use std::time::Duration;

use easyroute_example::{Answer, ApiError, EasyRoute, Error};
use serde_json::{Value, json};
use wiremock::{
    Mock, MockServer, ResponseTemplate,
    matchers::{body_json, header, method, path},
};

fn answer(text: &str, finish_reason: &str) -> Value {
    json!({
        "id": "chatcmpl-1",
        "object": "chat.completion",
        "created": 1_798_600_000,
        "model": "deepseek-v4.1-flash",
        "choices": [{
            "index": 0,
            "finish_reason": finish_reason,
            "message": { "role": "assistant", "content": text },
        }],
        "usage": { "prompt_tokens": 12, "completion_tokens": 5, "total_tokens": 17, "cost": 0.000_111 },
    })
}

/// Starts a local EasyRoute. On drop it checks that it has received exactly one request.
async fn fake_api(response: ResponseTemplate) -> (MockServer, EasyRoute) {
    let server = MockServer::start().await;

    Mock::given(method("POST"))
        .and(path("/v1/chat/completions"))
        .respond_with(response.insert_header("X-Request-Id", "req_test"))
        .expect(1)
        .mount(&server)
        .await;

    let client = client(&server);
    (server, client)
}

fn client(server: &MockServer) -> EasyRoute {
    EasyRoute::new("test-key")
        .with_base_url(format!("{}/v1", server.uri()))
        .with_timeout(Duration::from_millis(300))
}

#[tokio::test]
async fn sends_the_documented_request() {
    let server = MockServer::start().await;
    Mock::given(method("POST"))
        .and(path("/v1/chat/completions"))
        .and(header("Authorization", "Bearer test-key"))
        .and(header("X-EasyRoute-Timeout", "25000"))
        .and(body_json(json!({
            "model": "deepseek-v4.1-flash",
            "max_tokens": 512,
            "messages": [{ "role": "user", "content": "What is a gateway?" }],
        })))
        .respond_with(ResponseTemplate::new(200).set_body_json(answer("It routes API calls.", "stop")))
        .expect(1)
        .mount(&server)
        .await;

    let answer = client(&server).ask("What is a gateway?").await.unwrap();

    assert_eq!(
        answer,
        Answer {
            text: "It routes API calls.".into(),
            model: "deepseek-v4.1-flash".into(),
            input_tokens: 12,
            output_tokens: 5,
            cost_usd: Some(0.000_111),
        }
    );
}

#[tokio::test]
async fn missing_cost_is_unknown_rather_than_zero() {
    let mut body = answer("Hello.", "stop");
    body["usage"].as_object_mut().unwrap().remove("cost");
    let (_server, client) = fake_api(ResponseTemplate::new(200).set_body_json(body)).await;

    assert_eq!(client.ask("Hi").await.unwrap().cost_usd, None);
}

#[tokio::test]
async fn rejects_unusable_answers() {
    for (text, finish_reason, expected) in [
        ("It routes", "length", "the answer is incomplete, finish reason: length"),
        (" ", "stop", "the model returned an empty answer"),
    ] {
        let body = answer(text, finish_reason);
        let (_server, client) = fake_api(ResponseTemplate::new(200).set_body_json(body)).await;

        assert_eq!(client.ask("Hi").await.unwrap_err().to_string(), expected);
    }
}

#[tokio::test]
async fn never_repeats_a_failed_request() {
    for (status, code, retryable) in [
        (401, "invalid_api_key", false),
        (402, "insufficient_balance", false),
        (429, "rate_limited", true),
        (429, "key_limit_reached", false),
        (503, "server_is_overloaded", true),
        (504, "deadline_exceeded", false),
    ] {
        let body = json!({ "error": { "message": "Explanation", "type": code, "code": code } });
        let (_server, client) = fake_api(ResponseTemplate::new(status).set_body_json(body)).await;

        let Error::Api(error) = client.ask("Hi").await.unwrap_err() else {
            panic!("{code}: an API error was expected");
        };

        assert_eq!(error.is_retryable(), retryable, "{code}");
        assert_eq!(
            error,
            ApiError {
                status,
                code: code.into(),
                message: "Explanation".into(),
                request_id: "req_test".into(),
                cost_usd: None,
            }
        );
    }
}

#[tokio::test]
async fn reports_the_cost_of_an_interrupted_attempt() {
    let body = json!({ "error": {
        "message": "Too slow",
        "code": "deadline_exceeded",
        "usage": { "cost": 0.0004 },
    } });
    let (_server, client) = fake_api(ResponseTemplate::new(504).set_body_json(body)).await;

    assert_eq!(
        client.ask("Hi").await.unwrap_err().to_string(),
        "EasyRoute error 504 deadline_exceeded: Too slow (request req_test), charged $0.000400"
    );
}

#[tokio::test]
async fn survives_an_error_that_is_not_json() {
    let (_server, client) = fake_api(ResponseTemplate::new(502).set_body_string("<h1>Bad Gateway</h1>")).await;

    assert_eq!(
        client.ask("Hi").await.unwrap_err().to_string(),
        "EasyRoute error 502 unknown_error: no explanation (request req_test)"
    );
}

#[tokio::test]
async fn does_not_repeat_the_request_after_a_client_timeout() {
    let slow = ResponseTemplate::new(200).set_delay(Duration::from_secs(5));
    let (_server, client) = fake_api(slow).await;

    let Error::Http(error) = client.ask("Hi").await.unwrap_err() else {
        panic!("an HTTP error was expected");
    };

    assert!(error.is_timeout());
}
