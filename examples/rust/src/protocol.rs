//! The part of the Chat Completions format that the example uses.

use serde::{Deserialize, Serialize};

use crate::{Answer, Error};

#[derive(Serialize)]
pub struct ChatRequest<'a> {
    pub model: &'a str,
    pub max_tokens: u32,
    pub messages: [Message<'a>; 1],
}

#[derive(Serialize)]
pub struct Message<'a> {
    pub role: &'a str,
    pub content: &'a str,
}

#[derive(Deserialize)]
pub struct ChatResponse {
    model: String,
    choices: Vec<Choice>,
    usage: Usage,
}

#[derive(Deserialize)]
struct Choice {
    finish_reason: Option<String>,
    message: Reply,
}

#[derive(Deserialize)]
struct Reply {
    content: Option<String>,
}

#[derive(Deserialize)]
struct Usage {
    prompt_tokens: u64,
    completion_tokens: u64,
    /// Added by EasyRoute to the standard fields.
    cost: Option<f64>,
}

impl ChatResponse {
    /// Checks that the answer is neither empty nor cut off.
    pub fn into_answer(self) -> Result<Answer, Error> {
        let choice = self.choices.into_iter().next().ok_or(Error::EmptyAnswer)?;

        match choice.finish_reason.as_deref() {
            Some("stop") => {}
            reason => return Err(Error::IncompleteAnswer(reason.unwrap_or("none").into())),
        }

        let text = choice.message.content.unwrap_or_default().trim().to_owned();
        if text.is_empty() {
            return Err(Error::EmptyAnswer);
        }

        Ok(Answer {
            text,
            model: self.model,
            input_tokens: self.usage.prompt_tokens,
            output_tokens: self.usage.completion_tokens,
            cost_usd: self.usage.cost,
        })
    }
}
