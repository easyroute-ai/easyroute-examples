use std::fmt;

use serde::Deserialize;

/// The question was not answered.
#[derive(Debug, thiserror::Error)]
pub enum Error {
    #[error(transparent)]
    Api(#[from] ApiError),
    #[error("no response from EasyRoute: {0}")]
    Http(#[from] reqwest::Error),
    #[error("the answer is incomplete, finish reason: {0}")]
    IncompleteAnswer(String),
    #[error("the model returned an empty answer")]
    EmptyAnswer,
}

/// An error response of EasyRoute.
#[derive(Debug, Clone, PartialEq, thiserror::Error)]
pub struct ApiError {
    pub status: u16,
    /// Stable: `insufficient_balance`, `deadline_exceeded` and so on.
    pub code: String,
    /// For people, in the language of the account.
    pub message: String,
    /// Finds the request in the EasyRoute log.
    pub request_id: String,
    /// Charged for interrupted attempts, `None` if unknown or nothing.
    pub cost_usd: Option<f64>,
}

impl ApiError {
    /// Whether it makes sense to repeat the request after a pause.
    ///
    /// `deadline_exceeded` is not on the list on purpose: every interrupted attempt is paid.
    #[must_use]
    pub fn is_retryable(&self) -> bool {
        matches!(
            self.code.as_str(),
            "rate_limited" | "too_many_concurrent" | "server_is_overloaded"
        )
    }

    pub(crate) fn parse(status: u16, request_id: String, body: &str) -> Self {
        #[derive(Default, Deserialize)]
        struct Body {
            error: Details,
        }

        #[derive(Default, Deserialize)]
        struct Details {
            code: Option<String>,
            message: Option<String>,
            usage: Option<Usage>,
        }

        #[derive(Deserialize)]
        struct Usage {
            cost: Option<f64>,
        }

        // Not every error is JSON: a proxy on the way may answer with an HTML page.
        let details = serde_json::from_str::<Body>(body).unwrap_or_default().error;

        Self {
            status,
            code: details.code.unwrap_or_else(|| "unknown_error".into()),
            message: details.message.unwrap_or_else(|| "no explanation".into()),
            request_id,
            cost_usd: details.usage.and_then(|usage| usage.cost),
        }
    }
}

impl fmt::Display for ApiError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        let Self {
            status,
            code,
            message,
            request_id,
            cost_usd,
        } = self;

        write!(f, "EasyRoute error {status} {code}: {message} (request {request_id})")?;

        if let Some(usd) = cost_usd {
            write!(f, ", charged ${usd:.6}")?;
        }

        Ok(())
    }
}
