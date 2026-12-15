from ai import LocalAI

class ChatService:
    def send_message(self, model: str, mode: str, messages: list, prompt: str):
        ai = LocalAI(model=model, mode=mode)

        ai.messages.extend(
            {
                "role": message.role,
                "content": message.content,
            }
            for message in messages
        )

        answer = ai.chat(prompt)

        if answer is None:
            return "ollama_unavailable"

        return answer

    def get_models(self):
        ai = LocalAI()
        return ai.get_models()

    def validate_model(self, model: str):
        ai = LocalAI()
        return ai.set_model(model)