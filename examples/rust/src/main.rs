//! Sends one question to an AI model through EasyRoute and prints the answer.

use std::{env, process::ExitCode};

use easyroute_example::EasyRoute;

#[tokio::main]
async fn main() -> ExitCode {
    let question = env::args().skip(1).collect::<Vec<_>>().join(" ");
    let api_key = env::var("EASYROUTE_API_KEY").unwrap_or_default();

    if question.is_empty() || api_key.is_empty() {
        eprintln!("Usage: EASYROUTE_API_KEY=... cargo run -- \"your question\"");
        return ExitCode::from(2);
    }

    match EasyRoute::new(api_key).ask(&question).await {
        Ok(answer) => {
            println!("{}", answer.text);
            eprintln!(
                "{}: {} input + {} output tokens, {}",
                answer.model,
                answer.input_tokens,
                answer.output_tokens,
                answer
                    .cost_usd
                    .map_or("cost not reported".into(), |usd| format!("${usd:.6}")),
            );
            ExitCode::SUCCESS
        }
        Err(error) => {
            eprintln!("{error}");
            ExitCode::FAILURE
        }
    }
}
