//! Asks AI models questions through the EasyRoute API over plain HTTP.

mod error;
mod protocol;

use std::time::Duration;

use reqwest::{Client, Response};

pub use error::{ApiError, Error};
use protocol::{ChatRequest, ChatResponse, Message};

const BASE_URL: &str = "https://api.easyroute.space/v1";
const MODEL: &str = "deepseek-v4.1-flash";
const MAX_TOKENS: u32 = 512;

/// EasyRoute stops waiting for the model after this time.
const SERVER_TIMEOUT: Duration = Duration::from_secs(25);

/// Longer than the server timeout on purpose: a request abandoned by the client
/// is still completed by the model and charged in full.
const CLIENT_TIMEOUT: Duration = Duration::from_secs(30);

/// A complete reply of the model.
#[derive(Debug, Clone, PartialEq)]
pub struct Answer {
    pub text: String,
    pub model: String,
    pub input_tokens: u64,
    pub output_tokens: u64,
    /// `None` if the API did not report it, which does not mean "free".
    pub cost_usd: Option<f64>,
}

/// A client that never retries on its own: one call to [`EasyRoute::ask`] is at most one paid request.
#[derive(Debug, Clone)]
pub struct EasyRoute {
    http: Client,
    api_key: String,
    base_url: String,
    timeout: Duration,
}

impl EasyRoute {
    #[must_use]
    pub fn new(api_key: impl Into<String>) -> Self {
        Self {
            http: Client::new(),
            api_key: api_key.into(),
            base_url: BASE_URL.into(),
            timeout: CLIENT_TIMEOUT,
        }
    }

    /// Replaces the API address, for example with a local server in tests.
    #[must_use]
    pub fn with_base_url(mut self, base_url: impl Into<String>) -> Self {
        self.base_url = base_url.into();
        self
    }

    /// Replaces the time to wait for a response.
    #[must_use]
    pub fn with_timeout(mut self, timeout: Duration) -> Self {
        self.timeout = timeout;
        self
    }

    /// Sends one question and returns the answer with its token usage and cost.
    ///
    /// # Errors
    ///
    /// Returns an [`Error`] if EasyRoute responds with an error or not at all,
    /// or if the answer is empty or cut off.
    pub async fn ask(&self, question: &str) -> Result<Answer, Error> {
        let response = self
            .http
            .post(format!("{}/chat/completions", self.base_url))
            .bearer_auth(&self.api_key)
            .header("X-EasyRoute-Timeout", SERVER_TIMEOUT.as_millis().to_string())
            .timeout(self.timeout)
            .json(&ChatRequest {
                model: MODEL,
                max_tokens: MAX_TOKENS,
                messages: [Message {
                    role: "user",
                    content: question,
                }],
            })
            .send()
            .await?;

        if !response.status().is_success() {
            return Err(read_error(response).await);
        }

        response.json::<ChatResponse>().await?.into_answer()
    }
}

async fn read_error(response: Response) -> Error {
    let status = response.status().as_u16();
    let request_id = response
        .headers()
        .get("x-request-id")
        .and_then(|id| id.to_str().ok())
        .unwrap_or_default()
        .to_owned();

    match response.text().await {
        Ok(body) => ApiError::parse(status, request_id, &body).into(),
        Err(error) => error.into(),
    }
}
