package space.easyroute.example;

/** Sends one question to an AI model through EasyRoute and prints the answer. */
public final class Ask {

    private Ask() {}

    public static void main(String[] args) {
        String question = String.join(" ", args);
        String apiKey = System.getenv("EASYROUTE_API_KEY");

        if (question.isBlank() || apiKey == null || apiKey.isBlank()) {
            System.err.println("Usage: EASYROUTE_API_KEY=... mvn -q compile exec:java -Dexec.args=\"your question\"");
            System.exit(2);
        }

        try (EasyRouteClient client = new EasyRouteClient(apiKey)) {
            Answer answer = client.ask(question);

            System.out.println(answer.text());
            System.err.printf(
                    "%s: %d input + %d output tokens, %s%n",
                    answer.model(),
                    answer.inputTokens(),
                    answer.outputTokens(),
                    answer.costUsd().map(Money::format).orElse("cost not reported"));
        } catch (EasyRouteException e) {
            System.err.println(e.getMessage());
            System.exit(1);
        }
    }
}
