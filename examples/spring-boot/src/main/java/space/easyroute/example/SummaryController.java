package space.easyroute.example;

import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;
import org.springframework.ai.chat.client.ChatClient;
import org.springframework.ai.chat.model.ChatResponse;
import org.springframework.ai.chat.model.Generation;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

/** Every call costs money: add authentication before publishing this endpoint. */
@RestController
class SummaryController {

    record SummaryRequest(@NotBlank @Size(max = 20_000) String text) {}

    record SummaryResponse(String summary) {}

    private final ChatClient chat;

    SummaryController(ChatClient.Builder chat) {
        this.chat = chat.defaultSystem("Summarize the text in two short sentences. Use the language of the text.")
                .build();
    }

    @PostMapping("/api/summaries")
    SummaryResponse summarize(@Valid @RequestBody SummaryRequest request) {
        ChatResponse response =
                chat.prompt().user(user -> user.text("{text}").param("text", request.text())).call().chatResponse();

        return new SummaryResponse(completeText(response));
    }

    /** Returns the text of the answer unless it is empty or cut off. */
    private static String completeText(ChatResponse response) {
        Generation answer = response == null ? null : response.getResult();
        if (answer == null || answer.getOutput().getText() == null || answer.getOutput().getText().isBlank()) {
            throw new UnusableAnswerException("The model returned an empty answer");
        }

        String finishReason = answer.getMetadata().getFinishReason();
        if (!"stop".equalsIgnoreCase(finishReason)) {
            throw new UnusableAnswerException("The answer is incomplete, finish reason: " + finishReason);
        }

        return answer.getOutput().getText().strip();
    }
}
